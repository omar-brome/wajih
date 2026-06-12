import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.models import Question, User
from app.schemas import QuestionOut
from app.security import get_current_user

router = APIRouter(prefix="/questions", tags=["questions"])


@router.get("", response_model=list[QuestionOut])
async def list_questions(
    category: str | None = Query(default=None),
    difficulty: str | None = Query(default=None),
    industry: str | None = Query(default=None),
    company: str | None = Query(default=None),
    q: str | None = Query(default=None, max_length=200),
    mena_only: bool = Query(default=False),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[Question]:
    stmt = select(Question).order_by(Question.category, Question.difficulty).limit(limit).offset(offset)
    if category:
        stmt = stmt.where(Question.category == category)
    if difficulty:
        stmt = stmt.where(Question.difficulty == difficulty)
    if industry:
        stmt = stmt.where(Question.industries.contains([industry]))
    if company:
        stmt = stmt.where(Question.companies.contains([company]))
    if mena_only:
        stmt = stmt.where(Question.is_mena_specific.is_(True))
    if q:
        stmt = stmt.where(or_(Question.text_en.ilike(f"%{q}%"), Question.text_ar.ilike(f"%{q}%")))
    rows = await db.scalars(stmt)
    return list(rows)


@router.get("/{question_id}", response_model=QuestionOut)
async def get_question(
    question_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Question:
    question = await db.get(Question, question_id)
    if question is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Question not found")
    return question
