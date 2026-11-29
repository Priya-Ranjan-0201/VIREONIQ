"""
User self-service endpoints for profile, GDPR/CCPA data export, and account deletion.
"""
from typing import Dict, Any
from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from api.deps import get_db, get_current_active_user
from db.models import User
from schemas.auth import UserResponse, MessageResponse
from services.security_governance_service import export_user_data, delete_user_account
from core.rate_limit import limiter

router = APIRouter()


@router.get("/me", response_model=UserResponse)
async def get_current_user_profile(
    current_user: User = Depends(get_current_active_user),
):
    """Returns the authenticated user's profile."""
    return current_user


@router.get("/me/export")
@limiter.limit("3/hour")
async def export_my_data(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> Dict[str, Any]:
    """Generates a complete GDPR/CCPA machine-readable JSON data export."""
    return await export_user_data(current_user.id, db)


@router.delete("/me/delete", response_model=MessageResponse)
@limiter.limit("2/day")
async def delete_my_account(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Executes a permanent self-service account deletion with cascading removal
    of profiles, resumes, credentials, skills, and active sessions.
    """
    await delete_user_account(current_user.id, db)
    return {
        "status": "success",
        "message": "Account, personal records, and active sessions have been permanently purged.",
    }
