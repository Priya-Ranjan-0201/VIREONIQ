"""
Abuse reporting endpoint with strict validation, rate limiting, and structured audit trails.
"""
import uuid
from typing import Optional, Literal
from pydantic import BaseModel, Field, EmailStr
from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from api.deps import get_db, get_optional_current_user
from db.models import User
from core.audit import log_security_event
from core.proxy import get_trusted_client_ip
from core.rate_limit import limiter

router = APIRouter()


class AbuseReportRequest(BaseModel):
    category: Literal[
        "spam",
        "harassment",
        "fraud",
        "impersonation",
        "security_vulnerability",
        "inappropriate_content",
        "other",
    ]
    target_type: Literal[
        "user",
        "job_posting",
        "resume",
        "interview",
        "comment",
        "company",
        "system",
    ]
    target_id: str = Field(..., min_length=1, max_length=128, description="Identifier of the reported resource or actor")
    details: str = Field(..., min_length=10, max_length=2000, description="Detailed description of the abusive behavior")
    reporter_email: Optional[EmailStr] = None


class AbuseReportResponse(BaseModel):
    status: str = "received"
    ticket_id: str
    message: str


@router.post("/report", response_model=AbuseReportResponse, status_code=status.HTTP_202_ACCEPTED)
@limiter.limit("5/minute")
async def report_abuse(
    request: Request,
    report: AbuseReportRequest,
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Accepts candidate/user abuse and safety reports.
    Validates payload limits, logs structured security alarm, and generates an auditable ticket.
    """
    ticket_id = f"ABUSE-{uuid.uuid4().hex[:12].upper()}"
    client_ip = get_trusted_client_ip(request)

    log_security_event(
        action="ABUSE_REPORT_SUBMITTED",
        outcome="RECEIVED",
        actor_id=str(current_user.id) if current_user else (report.reporter_email or "anonymous"),
        resource_type=report.target_type,
        resource_id=report.target_id,
        ip=client_ip,
        metadata={
            "ticket_id": ticket_id,
            "category": report.category,
            "target_type": report.target_type,
            "details_length": len(report.details),
        },
    )

    return {
        "status": "received",
        "ticket_id": ticket_id,
        "message": "Report received and queued for trust & safety moderation review.",
    }
