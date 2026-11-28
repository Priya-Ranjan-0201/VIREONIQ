import uuid
from fastapi import APIRouter, Depends, status, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession
from core.config import settings
from core.security import decode_token
from db.session import get_db
from schemas.auth import (
    UserRegisterRequest, LoginRequest, TokenResponse, UserResponse,
    VerifyEmailRequest, ResendVerificationRequest, ForgotPasswordRequest,
    ResetPasswordRequest, MessageResponse,
    MFASetupResponse, MFAEnableRequest, MFAEnableResponse, MFAVerifyRequest, MFADisableRequest,
    SessionInfoResponse, LoginHistoryResponse
)
from services import auth_service
from api import deps
from db.models import User
from core.rate_limit import limiter

router = APIRouter()

@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("5/minute")
async def register(
    request: Request,
    user_in: UserRegisterRequest,
    db: AsyncSession = Depends(get_db),
):
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get('user-agent')
    user = await auth_service.register_user(db, user_in, ip_address, user_agent)
    return user

@router.post("/login", response_model=TokenResponse)
@limiter.limit("5/minute")
async def login(
    request: Request,
    response: Response,
    login_in: LoginRequest,
    db: AsyncSession = Depends(get_db),
):
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get('user-agent')
    
    auth_data = await auth_service.authenticate(db, login_in, ip_address, user_agent)
    
    if auth_data.get("mfa_required"):
        return {
            "access_token": "",
            "token_type": "bearer",
            "expires_in": auth_data.get("expires_in", 300),
            "mfa_required": True,
            "mfa_token": auth_data.get("mfa_token"),
        }

    response.set_cookie(
        key="access_token",
        value=auth_data["access_token"],
        httponly=True,
        secure=settings.is_production,
        samesite="lax",
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )
    response.set_cookie(
        key="refresh_token",
        value=auth_data["refresh_token"],
        httponly=True,
        secure=settings.is_production,
        samesite="lax",
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60
    )
    
    return {
        "access_token": auth_data["access_token"],
        "token_type": auth_data["token_type"],
        "expires_in": auth_data["expires_in"]
    }


@router.post("/refresh", response_model=TokenResponse)
@limiter.limit("30/minute")
async def refresh_token_endpoint(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    refresh_cookie = request.cookies.get("refresh_token")
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get('user-agent')

    auth_data = await auth_service.refresh_session(db, refresh_cookie, ip_address, user_agent)

    response.set_cookie(
        key="access_token",
        value=auth_data["access_token"],
        httponly=True,
        secure=settings.is_production,
        samesite="lax",
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )
    response.set_cookie(
        key="refresh_token",
        value=auth_data["refresh_token"],
        httponly=True,
        secure=settings.is_production,
        samesite="lax",
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60
    )

    return {
        "access_token": auth_data["access_token"],
        "token_type": auth_data["token_type"],
        "expires_in": auth_data["expires_in"]
    }


@router.post("/logout")
async def logout(
    request: Request,
    response: Response,
    current_user: User = Depends(deps.get_current_user),
    db: AsyncSession = Depends(get_db),
):
    refresh_token = request.cookies.get("refresh_token")
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get('user-agent')
    
    token = await deps.oauth2_scheme_optional(request) or request.cookies.get("access_token")
    access_jti = None
    if token:
        try:
            payload = decode_token(token)
            access_jti = payload.get("jti")
        except Exception:
            pass
    
    await auth_service.logout(db, current_user.id, access_jti, refresh_token, ip_address, user_agent)
    
    response.delete_cookie("access_token")
    response.delete_cookie("refresh_token")
    return {"message": "Successfully logged out"}

@router.get("/me", response_model=UserResponse)
async def get_me(
    current_user: User = Depends(deps.get_current_active_user)
):
    return current_user


@router.post("/verify-email", response_model=MessageResponse)
@limiter.limit("10/minute")
async def verify_email_endpoint(
    request: Request,
    payload: VerifyEmailRequest,
    db: AsyncSession = Depends(get_db),
):
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")
    res = await auth_service.verify_email(db, payload.token, ip_address, user_agent)
    return res


@router.post("/resend-verification", response_model=MessageResponse)
@limiter.limit("3/hour")
async def resend_verification_endpoint(
    request: Request,
    payload: ResendVerificationRequest,
    db: AsyncSession = Depends(get_db),
):
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")
    res = await auth_service.request_email_verification(db, payload.email, ip_address, user_agent)
    return res


@router.post("/forgot-password", response_model=MessageResponse)
@limiter.limit("3/hour")
async def forgot_password_endpoint(
    request: Request,
    payload: ForgotPasswordRequest,
    db: AsyncSession = Depends(get_db),
):
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")
    res = await auth_service.request_password_reset(db, payload.email, ip_address, user_agent)
    return res


@router.post("/reset-password", response_model=MessageResponse)
@limiter.limit("5/hour")
async def reset_password_endpoint(
    request: Request,
    payload: ResetPasswordRequest,
    db: AsyncSession = Depends(get_db),
):
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")
    res = await auth_service.reset_password(db, payload.token, payload.new_password, ip_address, user_agent)
    return res


@router.delete("/me", response_model=MessageResponse)
@limiter.limit("5/hour")
async def delete_me_endpoint(
    request: Request,
    response: Response,
    current_user: User = Depends(deps.get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    refresh_token = request.cookies.get("refresh_token")
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")

    token = await deps.oauth2_scheme(request)
    payload = decode_token(token)
    access_jti = payload.get("jti")

    await auth_service.delete_user_account_session(
        db, current_user.id, access_jti, refresh_token, ip_address, user_agent
    )
    response.delete_cookie("refresh_token")
    return {"message": "Account deleted successfully and all sessions revoked.", "status": "success"}


@router.post("/mfa/setup", response_model=MFASetupResponse)
@limiter.limit("5/minute")
async def mfa_setup_endpoint(
    request: Request,
    current_user: User = Depends(deps.get_current_active_user),
):
    return await auth_service.setup_mfa(current_user.id, current_user.email)


@router.post("/mfa/enable", response_model=MFAEnableResponse)
@limiter.limit("5/minute")
async def mfa_enable_endpoint(
    request: Request,
    payload: MFAEnableRequest,
    current_user: User = Depends(deps.get_current_active_user),
):
    return await auth_service.enable_mfa(current_user.id, payload.code)


@router.post("/mfa/verify", response_model=TokenResponse)
@limiter.limit("10/minute")
async def mfa_verify_endpoint(
    request: Request,
    response: Response,
    payload: MFAVerifyRequest,
    db: AsyncSession = Depends(get_db),
):
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")
    auth_data = await auth_service.verify_mfa_challenge(
        db, payload.mfa_token, payload.code, ip_address, user_agent
    )
    
    response.set_cookie(
        key="access_token",
        value=auth_data["access_token"],
        httponly=True,
        secure=settings.is_production,
        samesite="lax",
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )
    response.set_cookie(
        key="refresh_token",
        value=auth_data["refresh_token"],
        httponly=True,
        secure=settings.is_production,
        samesite="lax",
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
    )
    
    return {
        "access_token": auth_data["access_token"],
        "token_type": auth_data["token_type"],
        "expires_in": auth_data["expires_in"],
        "mfa_required": False,
    }


@router.post("/mfa/disable", response_model=MessageResponse)
@limiter.limit("5/minute")
async def mfa_disable_endpoint(
    request: Request,
    payload: MFADisableRequest,
    current_user: User = Depends(deps.get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await auth_service.disable_mfa(db, current_user, payload.password, payload.code)


@router.get("/sessions", response_model=list[SessionInfoResponse])
@limiter.limit("20/minute")
async def list_sessions_endpoint(
    request: Request,
    current_user: User = Depends(deps.get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await auth_service.list_user_sessions(db, current_user.id)


@router.delete("/sessions/{session_id}", response_model=MessageResponse)
@limiter.limit("10/minute")
async def revoke_session_endpoint(
    request: Request,
    session_id: uuid.UUID,
    current_user: User = Depends(deps.get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    await auth_service.revoke_user_session(db, current_user.id, session_id)
    return {"status": "success", "message": "Session revoked successfully."}


@router.get("/login-history", response_model=list[LoginHistoryResponse])
@limiter.limit("20/minute")
async def get_login_history_endpoint(
    request: Request,
    current_user: User = Depends(deps.get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await auth_service.get_user_login_history(db, current_user.id)
