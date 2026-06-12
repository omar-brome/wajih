from datetime import date

from fastapi import HTTPException, status
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models import AiUsage, User


async def consume_ai_quota(db: AsyncSession, user: User) -> None:
    """Atomically count one AI call against today's free-tier quota (429 when exhausted)."""
    stmt = (
        pg_insert(AiUsage)
        .values(user_id=user.id, usage_date=date.today(), calls=1)
        .on_conflict_do_update(
            index_elements=[AiUsage.user_id, AiUsage.usage_date],
            set_={"calls": AiUsage.calls + 1},
        )
        .returning(AiUsage.calls)
    )
    calls = (await db.execute(stmt)).scalar_one()
    await db.commit()
    if calls > settings.free_tier_daily_ai_calls:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Daily free-tier limit of {settings.free_tier_daily_ai_calls} AI calls reached. Resets at midnight.",
        )


async def ai_calls_today(db: AsyncSession, user: User) -> int:
    usage = await db.get(AiUsage, (user.id, date.today()))
    return usage.calls if usage else 0
