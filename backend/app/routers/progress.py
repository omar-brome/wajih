from fastapi import APIRouter, Depends
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db import get_db
from app.models import Question, User, UserProgress
from app.rate_limit import ai_calls_today
from app.schemas import ProgressOut, QuestionOut
from app.security import get_current_user

router = APIRouter(prefix="/progress", tags=["progress"])


def _readiness(progress: UserProgress) -> int:
    """0-100 readiness: 70% weighted average score + up to 30 points for volume (10 sessions)."""
    avg = float(progress.avg_score) if progress.avg_score is not None else 0.0
    volume = min(progress.sessions_done or 0, 10) * 3
    return min(100, round(avg * 0.7 + volume))


@router.get("", response_model=ProgressOut)
async def get_progress(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProgressOut:
    progress = await db.get(UserProgress, user.id)
    if progress is None:
        progress = UserProgress(user_id=user.id)
        db.add(progress)
        await db.commit()
        await db.refresh(progress)

    # "Practice today": one question targeting the weakest category, biased to the user's industries
    stmt = select(Question).order_by(func.random()).limit(1)
    if progress.weakest_category:
        stmt = stmt.where(Question.category == progress.weakest_category)
    if user.target_industries:
        stmt = stmt.where(
            or_(Question.industries == [], Question.industries.overlap(user.target_industries))
        )
    recommended = await db.scalar(stmt)
    if recommended is None:
        recommended = await db.scalar(select(Question).order_by(func.random()).limit(1))

    return ProgressOut(
        sessions_done=progress.sessions_done or 0,
        questions_answered=progress.questions_answered or 0,
        avg_score=float(progress.avg_score) if progress.avg_score is not None else None,
        strongest_category=progress.strongest_category,
        weakest_category=progress.weakest_category,
        streak_days=progress.streak_days or 0,
        last_active=progress.last_active,
        readiness_score=_readiness(progress),
        ai_calls_today=await ai_calls_today(db, user),
        ai_calls_limit=settings.free_tier_daily_ai_calls,
        recommended_question=QuestionOut.model_validate(recommended) if recommended else None,
    )
