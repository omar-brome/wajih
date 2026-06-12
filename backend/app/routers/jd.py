import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai import json_schemas, prompts
from app.ai.client import complete_json
from app.db import get_db
from app.models import JobDescription, User
from app.rate_limit import consume_ai_quota
from app.schemas import JdAnalyzeIn, JdOut
from app.security import get_current_user

router = APIRouter(prefix="/jd", tags=["job descriptions"])


@router.post("/analyze", response_model=JdOut, status_code=status.HTTP_201_CREATED)
async def analyze_jd(
    body: JdAnalyzeIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> JobDescription:
    await consume_ai_quota(db, user)
    jd = JobDescription(
        user_id=user.id,
        company_name=body.company_name,
        role_title=body.role_title,
        jd_text=body.jd_text,
        country=body.country or user.country,
        industry=body.industry,
    )
    db.add(jd)
    await db.flush()

    system, prompt = prompts.jd_analysis_prompt(jd, user)
    jd.ai_analysis = await complete_json(
        system=system, prompt=prompt, schema=json_schemas.JD_ANALYSIS,
        max_tokens=4096, thinking=True,
    )
    await db.commit()
    await db.refresh(jd)
    return jd


@router.get("", response_model=list[JdOut])
async def list_jds(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[JobDescription]:
    rows = await db.scalars(
        select(JobDescription)
        .where(or_(JobDescription.user_id == user.id, JobDescription.is_public.is_(True)))
        .order_by(JobDescription.is_public, JobDescription.created_at.desc())
        .limit(100)
    )
    return list(rows)


@router.get("/{jd_id}", response_model=JdOut)
async def get_jd(
    jd_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> JobDescription:
    jd = await db.get(JobDescription, jd_id)
    if jd is None or (jd.user_id != user.id and not jd.is_public):
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Job description not found")
    return jd


@router.post("/{jd_id}/analyze", response_model=JdOut)
async def analyze_existing_jd(
    jd_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> JobDescription:
    """Analyze an existing JD. Public seeded JDs are cloned into a private copy first —
    the analysis contains personal CV gaps, so it must never be cached on a shared row."""
    jd = await db.get(JobDescription, jd_id)
    if jd is None or (jd.user_id != user.id and not jd.is_public):
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Job description not found")
    if jd.user_id == user.id and jd.ai_analysis:
        return jd

    if jd.user_id != user.id:
        jd = JobDescription(
            user_id=user.id,
            company_name=jd.company_name,
            role_title=jd.role_title,
            jd_text=jd.jd_text,
            country=jd.country,
            industry=jd.industry,
        )
        db.add(jd)
        await db.flush()

    await consume_ai_quota(db, user)
    system, prompt = prompts.jd_analysis_prompt(jd, user)
    jd.ai_analysis = await complete_json(
        system=system, prompt=prompt, schema=json_schemas.JD_ANALYSIS,
        max_tokens=4096, thinking=True,
    )
    await db.commit()
    await db.refresh(jd)
    return jd
