from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.models import SalaryData, User
from app.schemas import SalaryOut, SalaryReportIn
from app.security import get_current_user

router = APIRouter(prefix="/salary", tags=["salary"])


@router.get("", response_model=list[SalaryOut])
async def query_salary(
    role: str | None = Query(default=None),
    country: str | None = Query(default=None),
    experience_band: str | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[SalaryData]:
    stmt = select(SalaryData).order_by(SalaryData.role_title, SalaryData.experience_band)
    if role:
        stmt = stmt.where(SalaryData.role_title.ilike(f"%{role}%"))
    if country:
        stmt = stmt.where(SalaryData.country == country)
    if experience_band:
        stmt = stmt.where(SalaryData.experience_band == experience_band)
    rows = await db.scalars(stmt.limit(60))
    return list(rows)


@router.get("/roles", response_model=list[str])
async def list_roles(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[str]:
    rows = await db.scalars(select(SalaryData.role_title).distinct().order_by(SalaryData.role_title))
    return list(rows)


@router.post("/report", response_model=SalaryOut, status_code=status.HTTP_201_CREATED)
async def report_salary(
    body: SalaryReportIn,
    user: User = Depends(get_current_user),  # auth gates spam; the row stores no user identity
    db: AsyncSession = Depends(get_db),
) -> SalaryData:
    row = SalaryData(
        role_title=body.role_title.strip().title(),
        industry=body.industry,
        country=body.country,
        experience_band=body.experience_band,
        currency=body.currency.upper(),
        salary_min=min(body.salary_min, body.salary_max),
        salary_max=max(body.salary_min, body.salary_max),
        salary_median=round((body.salary_min + body.salary_max) / 2),
        includes_benefits=body.includes_benefits,
        source="user_report",
    )
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return row
