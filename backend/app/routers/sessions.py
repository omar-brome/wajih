import json
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.ai import json_schemas, prompts
from app.ai.client import complete_json, stream_json
from app.db import SessionLocal, get_db
from app.models import (
    InterviewSession,
    InterviewTurn,
    JobDescription,
    Question,
    SalaryData,
    User,
    UserProgress,
)
from app.rate_limit import consume_ai_quota
from app.schemas import GenerateQuestionsIn, SessionCreateIn, SessionDetailOut, SessionOut, TurnIn
from app.security import get_current_user

router = APIRouter(prefix="/sessions", tags=["sessions"])

SSE_HEADERS = {"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}

# salary-coach feedback has no numeric score; map the rating so progress tracking still works
_RATING_SCORES = {"strong": 85, "adequate": 65, "weak": 40}


def _sse(payload: dict | str) -> str:
    if isinstance(payload, str):
        return f"data: {payload}\n\n"
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"


async def _owned_session(
    db: AsyncSession, user: User, session_id: uuid.UUID, *, with_turns: bool = False
) -> InterviewSession:
    stmt = select(InterviewSession).where(
        InterviewSession.id == session_id, InterviewSession.user_id == user.id
    )
    if with_turns:
        stmt = stmt.options(selectinload(InterviewSession.turns))
    session = await db.scalar(stmt)
    if session is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Session not found")
    return session


def _bank_question_item(q: Question, language: str) -> dict:
    text = q.text_en
    if language == "ar" and q.text_ar:
        text = q.text_ar
    elif language == "fr" and q.text_fr:
        text = q.text_fr
    return {
        "text": text,
        "category": q.category or "behavioral",
        "difficulty": "medium",
        "what_interviewer_is_really_testing": "",
        "suggested_framework": q.framework or "none",
        "time_guidance_seconds": 120,
    }


def _touch_progress(progress: UserProgress, score: int | None) -> None:
    now = datetime.now(timezone.utc)
    today = now.date()
    last = progress.last_active.date() if progress.last_active else None
    if last is None or last < today - timedelta(days=1):
        progress.streak_days = 1
    elif last == today - timedelta(days=1):
        progress.streak_days = (progress.streak_days or 0) + 1
    progress.last_active = now
    if score is not None:
        answered = progress.questions_answered or 0
        prev_avg = float(progress.avg_score) if progress.avg_score is not None else 0.0
        progress.avg_score = round((prev_avg * answered + score) / (answered + 1), 1)
    progress.questions_answered = (progress.questions_answered or 0) + 1


async def _recompute_categories(db: AsyncSession, user_id: uuid.UUID, progress: UserProgress) -> None:
    rows = (
        await db.execute(
            select(InterviewTurn.category, func.avg(InterviewTurn.score))
            .join(InterviewSession, InterviewTurn.session_id == InterviewSession.id)
            .where(
                InterviewSession.user_id == user_id,
                InterviewTurn.category.is_not(None),
                InterviewTurn.score.is_not(None),
            )
            .group_by(InterviewTurn.category)
        )
    ).all()
    if rows:
        rows.sort(key=lambda r: r[1])
        progress.weakest_category = rows[0][0]
        progress.strongest_category = rows[-1][0]


@router.post("", response_model=SessionOut, status_code=status.HTTP_201_CREATED)
async def create_session(
    body: SessionCreateIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> InterviewSession:
    question_set = None
    if body.question_id is not None:
        question = await db.get(Question, body.question_id)
        if question is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Question not found")
        question_set = [_bank_question_item(question, body.language)]
    if body.jd_id is not None:
        jd = await db.get(JobDescription, body.jd_id)
        if jd is None or (jd.user_id != user.id and not jd.is_public):
            raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Job description not found")

    session = InterviewSession(
        user_id=user.id,
        jd_id=body.jd_id,
        session_type=body.session_type,
        language=body.language,
        status="in_progress",
        question_set=question_set,
    )
    db.add(session)
    await db.commit()
    await db.refresh(session)
    return session


@router.post("/{session_id}/questions", response_model=SessionOut)
async def generate_questions(
    session_id: uuid.UUID,
    body: GenerateQuestionsIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> InterviewSession:
    session = await _owned_session(db, user, session_id)
    if session.status != "in_progress":
        raise HTTPException(status.HTTP_409_CONFLICT, detail="Session is not in progress")
    if session.question_set:
        return session  # already generated (cached)

    await consume_ai_quota(db, user)
    jd = await db.get(JobDescription, session.jd_id) if session.jd_id else None
    system, prompt = prompts.question_set_prompt(session, jd, user, body.count)
    result = await complete_json(
        system=system, prompt=prompt, schema=json_schemas.QUESTION_SET, max_tokens=6144
    )
    session.question_set = result["questions"]
    await db.commit()
    await db.refresh(session)
    return session


@router.post("/{session_id}/turns")
async def submit_turn(
    session_id: uuid.UUID,
    body: TurnIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> StreamingResponse:
    """Submit an answer; AI feedback streams back as SSE.

    Events: {"type":"delta","text":...}* then {"type":"complete","turn":{...}} then [DONE].
    """
    session = await _owned_session(db, user, session_id)
    if session.status != "in_progress":
        raise HTTPException(status.HTTP_409_CONFLICT, detail="Session is not in progress")
    if not session.question_set or body.question_index >= len(session.question_set):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="Invalid question index")
    existing = await db.scalar(
        select(InterviewTurn).where(
            InterviewTurn.session_id == session.id,
            InterviewTurn.turn_number == body.question_index + 1,
        )
    )
    if existing is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="This question was already answered")

    await consume_ai_quota(db, user)
    question = session.question_set[body.question_index]
    jd = await db.get(JobDescription, session.jd_id) if session.jd_id else None

    is_salary = session.session_type == "salary_negotiation" or question.get("category") == "salary"
    if is_salary:
        country = user.country or (jd.country if jd else None)
        role = (jd.role_title if jd else None) or user.target_role or ""
        role_keyword = role.split()[0] if role.split() else ""
        market_rows = []
        if country:
            market_rows = list(
                await db.scalars(
                    select(SalaryData)
                    .where(
                        SalaryData.country == country,
                        SalaryData.role_title.ilike(f"%{role_keyword}%"),
                    )
                    .limit(6)
                )
            )
        system, prompt = prompts.salary_coach_prompt(question, body.user_answer, user, jd, market_rows)
        schema = json_schemas.SALARY_COACH
    else:
        system, prompt = prompts.answer_feedback_prompt(question, body.user_answer, session, jd)
        schema = json_schemas.ANSWER_FEEDBACK

    # Captured primitives only — the generator runs after this request-scoped db closes.
    sid, uid = session.id, user.id
    question_text = question.get("text", "")
    category = question.get("category")
    turn_number = body.question_index + 1
    user_answer = body.user_answer

    async def event_stream():
        try:
            feedback: dict | None = None
            async for kind, payload in stream_json(
                system=system, prompt=prompt, schema=schema, max_tokens=4096
            ):
                if kind == "delta":
                    yield _sse({"type": "delta", "text": payload})
                else:
                    feedback = payload
            assert feedback is not None
            score = feedback.get("score")
            if score is None:
                score = _RATING_SCORES.get(feedback.get("approach_rating", ""), 50)

            async with SessionLocal() as wdb:
                turn = InterviewTurn(
                    session_id=sid,
                    question_text=question_text,
                    category=category,
                    user_answer=user_answer,
                    ai_feedback=feedback,
                    score=score,
                    turn_number=turn_number,
                )
                wdb.add(turn)
                progress = await wdb.get(UserProgress, uid)
                if progress is None:
                    progress = UserProgress(user_id=uid)
                    wdb.add(progress)
                _touch_progress(progress, score)
                await wdb.commit()
                await wdb.refresh(turn)
                turn_id = str(turn.id)

            yield _sse({"type": "complete", "turn_id": turn_id, "score": score, "feedback": feedback})
            yield _sse("[DONE]")
        except Exception as exc:  # surface AI/db failures to the client instead of a dead stream
            yield _sse({"type": "error", "detail": str(exc)})
            yield _sse("[DONE]")

    return StreamingResponse(event_stream(), media_type="text/event-stream", headers=SSE_HEADERS)


@router.post("/{session_id}/complete")
async def complete_session(
    session_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> StreamingResponse:
    """Generate the post-session debrief (prompt #5), streamed as SSE."""
    session = await _owned_session(db, user, session_id, with_turns=True)
    if session.status == "completed" and session.debrief:
        async def cached():
            yield _sse({"type": "complete", "debrief": session.debrief, "overall_score": session.overall_score})
            yield _sse("[DONE]")
        return StreamingResponse(cached(), media_type="text/event-stream", headers=SSE_HEADERS)

    if not session.turns:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="No answers submitted yet")

    await consume_ai_quota(db, user)
    jd = await db.get(JobDescription, session.jd_id) if session.jd_id else None
    system, prompt = prompts.debrief_prompt(session, session.turns, user, jd)
    scores = [t.score for t in session.turns if t.score is not None]
    overall = round(sum(scores) / len(scores)) if scores else 0
    sid, uid = session.id, user.id

    async def event_stream():
        try:
            debrief: dict | None = None
            async for kind, payload in stream_json(
                system=system, prompt=prompt, schema=json_schemas.DEBRIEF, max_tokens=4096
            ):
                if kind == "delta":
                    yield _sse({"type": "delta", "text": payload})
                else:
                    debrief = payload
            assert debrief is not None

            async with SessionLocal() as wdb:
                db_session = await wdb.get(InterviewSession, sid)
                db_session.status = "completed"
                db_session.ended_at = datetime.now(timezone.utc)
                db_session.overall_score = overall
                db_session.debrief = debrief
                progress = await wdb.get(UserProgress, uid)
                if progress is None:
                    progress = UserProgress(user_id=uid)
                    wdb.add(progress)
                progress.sessions_done = (progress.sessions_done or 0) + 1
                await _recompute_categories(wdb, uid, progress)
                await wdb.commit()

            yield _sse({"type": "complete", "debrief": debrief, "overall_score": overall})
            yield _sse("[DONE]")
        except Exception as exc:
            yield _sse({"type": "error", "detail": str(exc)})
            yield _sse("[DONE]")

    return StreamingResponse(event_stream(), media_type="text/event-stream", headers=SSE_HEADERS)


@router.get("", response_model=list[SessionOut])
async def list_sessions(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[InterviewSession]:
    rows = await db.scalars(
        select(InterviewSession)
        .where(InterviewSession.user_id == user.id)
        .order_by(InterviewSession.started_at.desc())
        .limit(50)
    )
    return list(rows)


@router.get("/{session_id}", response_model=SessionDetailOut)
async def get_session(
    session_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> InterviewSession:
    return await _owned_session(db, user, session_id, with_turns=True)
