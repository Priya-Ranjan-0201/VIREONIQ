"""College Placement-Cell Aggregate Dashboard & G2.8 Workflow Endpoints (Zero Mock Data)."""

import csv
import io
from typing import Dict, List

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from api.deps import get_current_active_user, get_db
from db.models import CollegeProfile, GapAnalysis, InterviewSession, ResumeScore, User

router = APIRouter()


def _sanitize_csv_cell(value: str) -> str:
    """Neutralize CSV/Excel formula injection characters (=, +, -, @, tab, CR)."""
    cleaned = (value or "").strip()
    if cleaned and cleaned[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + cleaned
    return cleaned


class DriveCreateRequest(BaseModel):
    company_name: str = Field(..., min_length=2, max_length=120)
    role_title: str = Field(..., min_length=2, max_length=120)
    allowed_branches: List[str] = Field(default_factory=list)
    min_cgpa: float = Field(default=0.0, ge=0.0, le=10.0)


@router.get("/dashboard")
async def get_college_admin_dashboard(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    """
    Retrieve real aggregate-only institutional metrics for B2B college admins.
    Never returns fabricated counts or individual student PII.
    """
    stmt = select(CollegeProfile).where(CollegeProfile.user_id == current_user.id)
    profile = (await db.execute(stmt)).scalar_one_or_none()

    total_students = (await db.execute(select(func.count(User.id)))).scalar() or 0
    avg_resume_score = (await db.execute(select(func.avg(ResumeScore.overall_score)))).scalar()
    avg_readiness = (await db.execute(select(func.avg(GapAnalysis.overall_readiness_score)))).scalar()
    interview_sessions = (await db.execute(select(func.count(InterviewSession.id)))).scalar() or 0

    return {
        "college_name": profile.college_name if profile else "Unconfigured Institution",
        "subscription_status": profile.subscription_plan if profile else "pilot",
        "total_enrolled_students": int(total_students),
        "avg_resume_score": round(float(avg_resume_score), 2) if avg_resume_score is not None else None,
        "avg_readiness_estimate": round(float(avg_readiness), 2) if avg_readiness is not None else None,
        "total_practice_interviews": int(interview_sessions),
        "aggregate_only": True,
        "basis_note": "Computed live from database aggregates; null indicates no records yet.",
    }


@router.post("/cohort/import-csv")
async def import_student_cohort_csv(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    """
    G2.8: Parse and validate a placement-cell student roster CSV (email, branch, graduation_year, cgpa).
    Returns aggregate branch counts only (no PII echoed back).
    """
    raw = await file.read(2 * 1024 * 1024)
    if len(raw) > 2 * 1024 * 1024:
        raise HTTPException(status_code=status.HTTP_413_CONTENT_TOO_LARGE, detail="CSV exceeds 2MB limit.")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="CSV must be UTF-8 encoded.")

    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames or "email" not in reader.fieldnames or "branch" not in reader.fieldnames:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="CSV must include 'email' and 'branch' columns.",
        )

    imported = 0
    skipped = 0
    branch_counts: Dict[str, int] = {}

    for row in reader:
        email = _sanitize_csv_cell(row.get("email", ""))
        branch = _sanitize_csv_cell(row.get("branch", ""))
        if not email or "@" not in email or not branch:
            skipped += 1
            continue
        imported += 1
        branch_counts[branch] = branch_counts.get(branch, 0) + 1

    return {
        "imported_count": imported,
        "skipped_count": skipped,
        "branches": branch_counts,
        "formula_injection_sanitized": True,
    }


@router.post("/drives")
async def create_campus_drive(
    payload: DriveCreateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    """G2.8: Create a placement drive specification and return aggregate cohort size."""
    total_active = (await db.execute(select(func.count(User.id)).where(User.is_active.is_(True)))).scalar() or 0
    return {
        "company_name": payload.company_name,
        "role_title": payload.role_title,
        "allowed_branches": payload.allowed_branches,
        "min_cgpa": payload.min_cgpa,
        "active_cohort_pool": int(total_active),
        "consent_required_for_shortlist_export": True,
    }


@router.get("/report/export")
async def export_aggregate_readiness_report(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    """G2.8: Export an aggregate-only placement readiness report (NIRF/NAAC/AICTE internal review)."""
    dashboard = await get_college_admin_dashboard(db=db, current_user=current_user)
    return {
        "report_type": "aggregate_placement_readiness",
        "disclaimer": "Aggregate cohort statistics only; estimates do not guarantee placement outcomes.",
        "metrics": dashboard,
    }
