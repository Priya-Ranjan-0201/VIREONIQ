"""G1 Non-Repeating Practice Question Engine endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from api import deps
from core.rate_limit import limiter
from db.models import User, UserQuestionHistory
from db.session import get_db
from schemas.practice import (
    PracticeFeedbackRequest,
    PracticeNextRequest,
    PracticeQuestionOut,
    PracticeReportRequest,
    PracticeReportResponse,
    PracticeSubmitRequest,
    PracticeSubmitResponse,
)
from services import question_engine

router = APIRouter()


@router.post("/next", response_model=PracticeQuestionOut)
@limiter.limit("30/minute")
async def get_next_practice_question(
    request: Request,
    payload: PracticeNextRequest,
    current_user: User = Depends(deps.get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Select the next non-repeating practice question server-side (never exposes solutions or hidden tests)."""
    try:
        q, rendered_prompt, vseed, reshuffled, resumed = await question_engine.select_next_question(
            db=db,
            user_id=current_user.id,
            category=payload.category,
            weak_topics=payload.weak_topics,
            resume_attempt=payload.resume_attempt,
            exclude_question_id=payload.exclude_question_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))

    return PracticeQuestionOut(
        id=q.id,
        category=q.category,
        topic=q.topic,
        difficulty=q.difficulty,
        title=q.title,
        prompt=rendered_prompt,
        starter_codes=q.starter_codes or {},
        source_name=q.source_name,
        license_type=q.license_type,
        variant_seed=vseed,
        pool_exhausted_reshuffled=reshuffled,
        resumed=resumed,
    )


@router.post("/submit", response_model=PracticeSubmitResponse)
@limiter.limit("30/minute")
async def submit_practice_attempt(
    request: Request,
    payload: PracticeSubmitRequest,
    current_user: User = Depends(deps.get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    passed, feedback = await question_engine.record_submission(
        db=db,
        user_id=current_user.id,
        question_id=payload.question_id,
        recorded_status=payload.status,
    )
    return PracticeSubmitResponse(
        question_id=payload.question_id,
        recorded_status=payload.status,
        passed=passed,
        feedback=feedback,
    )


@router.post("/report", response_model=PracticeReportResponse)
@limiter.limit("10/minute")
async def report_practice_question(
    request: Request,
    payload: PracticeReportRequest,
    current_user: User = Depends(deps.get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        count, retired = await question_engine.report_question(
            db=db,
            user_id=current_user.id,
            question_id=payload.question_id,
            reason=payload.reason,
            details=payload.details,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    return PracticeReportResponse(
        question_id=payload.question_id,
        report_count=count,
        retired=retired,
    )


@router.post("/feedback")
@limiter.limit("30/minute")
async def submit_question_feedback(
    request: Request,
    payload: PracticeFeedbackRequest,
    current_user: User = Depends(deps.get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = (
        select(UserQuestionHistory)
        .where(
            UserQuestionHistory.user_id == current_user.id,
            UserQuestionHistory.question_id == payload.question_id,
        )
        .order_by(UserQuestionHistory.served_at.desc())
        .limit(1)
    )
    hist = (await db.execute(stmt)).scalars().first()
    if hist:
        hist.quality_rating = payload.rating
        await db.commit()
    return {"status": "recorded", "rating": payload.rating}
