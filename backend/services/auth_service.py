import json
import uuid
from datetime import datetime, timedelta, timezone
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from core.mfa import (
    generate_totp_secret,
    verify_totp_token,
    get_provisioning_uri,
    generate_backup_codes,
    verify_and_burn_backup_code,
)

from core.security import (
    verify_password, create_access_token, create_refresh_token, decode_token,
    create_email_verification_token, decode_email_verification_token,
    create_password_reset_token, decode_password_reset_token,
    validate_password_complexity, check_rate_limit, get_password_hash
)
from core.redis import redis_client
from core.config import settings
from db.models import User, Role
from crud import crud_user, crud_auth
from schemas.auth import LoginRequest, UserRegisterRequest
from jwt.exceptions import PyJWTError

ALLOWED_SELF_REGISTRATION_ROLES = {"user", "student", "candidate"}


async def register_user(db: AsyncSession, obj_in: UserRegisterRequest, ip_address: str = None, user_agent: str = None):
    if settings.INVITE_ONLY_SIGNUP:
        invite = (getattr(obj_in, "invite_code", None) or "").strip()
        if invite not in settings.VALID_INVITE_CODES:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Registration is currently invite-only. Please provide a valid invite code or join the waitlist.",
            )

    requested_role = (obj_in.role_name or "User").strip()
    if requested_role.lower() not in ALLOWED_SELF_REGISTRATION_ROLES:
        await crud_auth.log_audit_event(
            db, user_id=None, action="REGISTER_FORBIDDEN_ROLE", ip_address=ip_address, user_agent=user_agent
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Self-registration is limited to candidate/user accounts.",
        )

    user = await crud_user.get_user_by_email(db, email=obj_in.email)
    if user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered.")

    # Resolve standard public role safely (default seeded 'User', falling back cleanly to 'candidate')
    role = await crud_user.get_role_by_name(db, name=requested_role)
    if not role and requested_role.lower() in {"student", "candidate", "user"}:
        for alias in ("User", "user", "candidate", "student"):
            role = await crud_user.get_role_by_name(db, name=alias)
            if role:
                break
    if not role:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Default registration role not configured.")

    user = await crud_user.create_user(db, obj_in=obj_in, role_id=role.id)
    await crud_auth.log_audit_event(db, user_id=user.id, action="REGISTER_SUCCESS", ip_address=ip_address, user_agent=user_agent)
    return user

async def authenticate(db: AsyncSession, obj_in: LoginRequest, ip_address: str = None, user_agent: str = None):
    lockout_key = f"login_lockout:{obj_in.email.lower()}"
    fail_key = f"login_fail:{obj_in.email.lower()}"
    if await redis_client.get(lockout_key):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Account temporarily locked due to repeated failed login attempts. Please try again later.",
        )

    user = await crud_user.get_user_by_email(db, email=obj_in.email)
    if not user:
        await crud_auth.log_audit_event(db, user_id=None, action="LOGIN_FAILED_NO_USER", ip_address=ip_address, user_agent=user_agent)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect email or password")
    
    if not verify_password(obj_in.password, user.password_hash):
        failures_raw = await redis_client.get(fail_key)
        failures = int(failures_raw) + 1 if failures_raw else 1
        await redis_client.set(fail_key, str(failures), ex=900)
        if failures >= 5:
            backoff_seconds = min(900, 30 * (2 ** (failures - 5)))
            await redis_client.set(lockout_key, "1", ex=backoff_seconds)
        await crud_auth.log_audit_event(db, user_id=user.id, action="LOGIN_FAILED_BAD_PASSWORD", ip_address=ip_address, user_agent=user_agent)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect email or password")

    # Clear failure/lockout state on successful authentication
    await redis_client.delete(fail_key)
    await redis_client.delete(lockout_key)
    
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Inactive user")

    role_name = ""
    if getattr(user, "role_id", None):
        role_obj = await db.get(Role, user.role_id)
        if role_obj and role_obj.name:
            role_name = role_obj.name.lower()

    mfa_enabled = await redis_client.get(f"user_mfa_enabled:{user.id}")
    # Enforce MFA challenge if user has enrolled MFA or is admin with active MFA
    if mfa_enabled or (role_name in ["admin", "superadmin"] and await redis_client.get(f"user_mfa:{user.id}")):
        from core.security import create_mfa_token
        mfa_token = create_mfa_token(subject=user.id, email=user.email, role=role_name)
        await crud_auth.log_audit_event(db, user_id=user.id, action="LOGIN_MFA_CHALLENGE", ip_address=ip_address, user_agent=user_agent)
        return {
            "access_token": "",
            "refresh_token": "",
            "token_type": "bearer",
            "expires_in": 300,
            "mfa_required": True,
            "mfa_token": mfa_token,
        }

    access_jti = str(uuid.uuid4())
    refresh_jti = str(uuid.uuid4())
    
    access_token = create_access_token(subject=user.id, jti=access_jti)
    
    expires_delta = timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    refresh_token = create_refresh_token(subject=user.id, jti=refresh_jti, expires_delta=expires_delta)
    
    expires_at = datetime.now(timezone.utc) + expires_delta
    await crud_auth.create_refresh_token(db, user_id=user.id, token=refresh_token, expires_at=expires_at)
    await crud_auth.create_session(db, user_id=user.id, ip_address=ip_address, user_agent=user_agent)
    await crud_auth.log_audit_event(db, user_id=user.id, action="LOGIN_SUCCESS", ip_address=ip_address, user_agent=user_agent)

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
    }

async def refresh_session(db: AsyncSession, refresh_token: str, ip_address: str = None, user_agent: str = None):
    credentials_exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired refresh token",
    )
    if not refresh_token:
        raise credentials_exc
    try:
        payload = decode_token(refresh_token)
        if payload.get("type") != "refresh" or not payload.get("sub"):
            raise credentials_exc
        user_id = uuid.UUID(payload["sub"])
    except (PyJWTError, ValueError):
        raise credentials_exc

    token_row = await crud_auth.get_refresh_token(db, refresh_token)
    if not token_row or token_row.revoked_at is not None:
        raise credentials_exc
    expires_at = token_row.expires_at
    if expires_at and expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if not expires_at or expires_at <= datetime.now(timezone.utc):
        raise credentials_exc

    user = await crud_user.get_user_by_id(db, user_id=user_id)
    if not user or not user.is_active:
        raise credentials_exc

    await crud_auth.revoke_refresh_token(db, token=refresh_token)

    access_jti = str(uuid.uuid4())
    refresh_jti = str(uuid.uuid4())
    new_access = create_access_token(subject=user.id, jti=access_jti)
    expires_delta = timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    new_refresh = create_refresh_token(subject=user.id, jti=refresh_jti, expires_delta=expires_delta)
    await crud_auth.create_refresh_token(db, user_id=user.id, token=new_refresh, expires_at=datetime.now(timezone.utc) + expires_delta)
    await crud_auth.log_audit_event(db, user_id=user.id, action="TOKEN_REFRESH_SUCCESS", ip_address=ip_address, user_agent=user_agent)

    return {
        "access_token": new_access,
        "refresh_token": new_refresh,
        "token_type": "bearer",
        "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    }


async def logout(db: AsyncSession, user_id: uuid.UUID, jti: str, refresh_token: str, ip_address: str = None, user_agent: str = None):
    if jti:
        await redis_client.setex(f"blacklist:{jti}", settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60, "revoked")
    
    if refresh_token:
        await crud_auth.revoke_refresh_token(db, token=refresh_token)
    
    await crud_auth.log_audit_event(db, user_id=user_id, action="LOGOUT_SUCCESS", ip_address=ip_address, user_agent=user_agent)


async def request_email_verification(
    db: AsyncSession, email: str, ip_address: str = None, user_agent: str = None
) -> dict:
    rate_key = f"rate:verify_email:{ip_address or 'anon'}"
    if not await check_rate_limit(rate_key, max_requests=5, window_seconds=60):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many verification requests. Please try again later.",
        )

    user = await crud_user.get_user_by_email(db, email=email)
    token = None
    if user and not user.is_email_verified:
        token = create_email_verification_token(subject=user.id, email=user.email)
        await crud_auth.log_audit_event(
            db, user_id=user.id, action="EMAIL_VERIFICATION_SENT", ip_address=ip_address, user_agent=user_agent
        )

    return {
        "message": "If the email is registered, a verification link has been dispatched.",
        "status": "success",
        "token_preview": token if not settings.is_production else None,
    }


async def verify_email(
    db: AsyncSession, token: str, ip_address: str = None, user_agent: str = None
) -> dict:
    try:
        payload = decode_email_verification_token(token)
        user_id = uuid.UUID(payload["sub"])
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired email verification token.",
        )

    user = await crud_user.verify_user_email(db, user_id=user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User associated with token not found.",
        )

    await crud_auth.log_audit_event(
        db, user_id=user.id, action="EMAIL_VERIFIED_SUCCESS", ip_address=ip_address, user_agent=user_agent
    )
    return {"message": "Email address verified successfully.", "status": "success"}


async def request_password_reset(
    db: AsyncSession, email: str, ip_address: str = None, user_agent: str = None
) -> dict:
    rate_key = f"rate:forgot_pwd:{ip_address or 'anon'}"
    if not await check_rate_limit(rate_key, max_requests=5, window_seconds=60):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many password reset requests. Please wait a minute before retrying.",
        )

    # Per-email rate limit: max 3 requests per hour
    email_clean = email.strip().lower()
    email_rate_key = f"rate:forgot_pwd:email:{email_clean}"
    if not await check_rate_limit(email_rate_key, max_requests=3, window_seconds=3600):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many password reset requests for this email. Please try again later.",
        )

    user = await crud_user.get_user_by_email(db, email=email)
    token = None
    if user and user.is_active:
        token = create_password_reset_token(subject=user.id, email=user.email)
        await crud_auth.log_audit_event(
            db, user_id=user.id, action="PASSWORD_RESET_REQUESTED", ip_address=ip_address, user_agent=user_agent
        )

    return {
        "message": "If this email is registered, a password reset link has been dispatched.",
        "status": "success",
        "token_preview": token if not settings.is_production else None,
    }


async def reset_password(
    db: AsyncSession, token: str, new_password: str, ip_address: str = None, user_agent: str = None
) -> dict:
    import time
    valid, err_msg = validate_password_complexity(new_password)
    if not valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=err_msg or "Password does not meet complexity requirements.",
        )

    try:
        payload = decode_password_reset_token(token)
        user_id = uuid.UUID(payload["sub"])
        jti = payload.get("jti")
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired password reset token.",
        )

    if not jti:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Malformed reset token.")

    used_key = f"used_reset_jti:{jti}"
    is_used = await redis_client.get(used_key)
    if is_used:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password reset token has already been used.",
        )

    new_hash = get_password_hash(new_password)
    user = await crud_user.update_user_password(db, user_id=user_id, new_password_hash=new_hash)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User account not found.")

    await redis_client.setex(used_key, 1800, "used")
    await crud_auth.revoke_all_user_refresh_tokens(db, user_id=user.id)
    # Instant cluster-wide invalidation of all existing JWT sessions
    await redis_client.setex(f"user_session_revoked_before:{user.id}", 86400 * 7, str(int(time.time())))
    await crud_auth.log_audit_event(
        db, user_id=user.id, action="PASSWORD_RESET_SUCCESS", ip_address=ip_address, user_agent=user_agent
    )

    return {"message": "Password has been successfully updated. All active sessions revoked.", "status": "success"}


async def delete_user_account_session(
    db: AsyncSession, user_id: uuid.UUID, jti: str = None, refresh_token: str = None, ip_address: str = None, user_agent: str = None
) -> dict:
    from services.security_governance_service import delete_user_account
    res = await delete_user_account(user_id, db)
    if jti:
        await redis_client.setex(f"blacklist:{jti}", settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60, "revoked")
    if refresh_token:
        await crud_auth.revoke_refresh_token(db, token=refresh_token)
    return res


async def setup_mfa(user_id: uuid.UUID, email: str) -> dict:
    secret = generate_totp_secret()
    # Cache pending secret for 10 minutes (600s)
    await redis_client.setex(f"mfa_pending:{user_id}", 600, secret)
    uri = get_provisioning_uri(secret, email)
    return {"secret": secret, "otpauth_url": uri}


async def enable_mfa(user_id: uuid.UUID, code: str) -> dict:
    pending_secret = await redis_client.get(f"mfa_pending:{user_id}")
    if not pending_secret:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No pending MFA setup found. Please initiate setup first."
        )
    
    if not verify_totp_token(pending_secret, code):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid 6-digit TOTP verification code."
        )
        
    plain_codes, hashed_codes = generate_backup_codes(8)
    mfa_payload = json.dumps({
        "secret": pending_secret,
        "backup_codes": hashed_codes
    })
    await redis_client.set(f"user_mfa:{user_id}", mfa_payload)
    await redis_client.set(f"user_mfa_enabled:{user_id}", "true")
    await redis_client.delete(f"mfa_pending:{user_id}")
    
    return {
        "status": "success",
        "message": "MFA has been successfully enabled.",
        "backup_codes": plain_codes
    }


async def verify_mfa_challenge(
    db: AsyncSession, mfa_token: str, code: str, ip_address: str = None, user_agent: str = None
) -> dict:
    from core.security import decode_mfa_token
    try:
        payload = decode_mfa_token(mfa_token)
        user_id = uuid.UUID(payload["sub"])
    except Exception:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired MFA challenge token.")
        
    # Check rate limit / lockout: 5 attempts per 15 minutes (900s)
    attempt_key = f"mfa_attempts:{user_id}"
    attempts_raw = await redis_client.get(attempt_key)
    attempts = int(attempts_raw) if attempts_raw else 0
    if attempts >= 5:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many failed MFA attempts. Account temporarily locked out. Please retry in 15 minutes."
        )
        
    user = await crud_user.get_user_by_id(db, user_id=user_id)
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User account is inactive or not found.")
        
    mfa_data_raw = await redis_client.get(f"user_mfa:{user.id}")
    if not mfa_data_raw:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="MFA credentials not enrolled for this account.")
        
    mfa_data = json.loads(mfa_data_raw)
    secret = mfa_data.get("secret", "")
    hashed_backup_codes = mfa_data.get("backup_codes", [])
    
    # 1. Try TOTP code
    is_valid = verify_totp_token(secret, code)
    
    # 2. Try backup code if not matching TOTP
    if not is_valid and hashed_backup_codes:
        matched_backup, remaining_codes = verify_and_burn_backup_code(code, hashed_backup_codes)
        if matched_backup:
            is_valid = True
            mfa_data["backup_codes"] = remaining_codes
            await redis_client.set(f"user_mfa:{user.id}", json.dumps(mfa_data))
            
    if not is_valid:
        new_attempts = attempts + 1
        await redis_client.setex(attempt_key, 900, str(new_attempts))
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid MFA code. {5 - new_attempts} attempt(s) remaining before temporary lockout."
        )
        
    # Valid code: clear lockout counter
    await redis_client.delete(attempt_key)
    
    access_jti = str(uuid.uuid4())
    refresh_jti = str(uuid.uuid4())
    access_token = create_access_token(subject=user.id, jti=access_jti)
    expires_delta = timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    refresh_token = create_refresh_token(subject=user.id, jti=refresh_jti, expires_delta=expires_delta)
    
    expires_at = datetime.now(timezone.utc) + expires_delta
    await crud_auth.create_refresh_token(db, user_id=user.id, token=refresh_token, expires_at=expires_at)
    await crud_auth.create_session(db, user_id=user.id, ip_address=ip_address, user_agent=user_agent)
    await crud_auth.log_audit_event(db, user_id=user.id, action="LOGIN_MFA_SUCCESS", ip_address=ip_address, user_agent=user_agent)
    
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        "mfa_required": False
    }


async def disable_mfa(db: AsyncSession, user: User, password: str, code: str) -> dict:
    role_name = ""
    if getattr(user, "role_id", None):
        role_obj = await db.get(Role, user.role_id)
        if role_obj and role_obj.name:
            role_name = role_obj.name.lower()

    if role_name in ["admin", "superadmin"]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="MFA is mandatory for administrator accounts.")
        
    if not verify_password(password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect password.")
        
    mfa_data_raw = await redis_client.get(f"user_mfa:{user.id}")
    if not mfa_data_raw:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="MFA is not currently enabled.")
        
    mfa_data = json.loads(mfa_data_raw)
    if not verify_totp_token(mfa_data.get("secret", ""), code):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid 6-digit TOTP verification code.")
        
    await redis_client.delete(f"user_mfa:{user.id}")
    await redis_client.delete(f"user_mfa_enabled:{user.id}")
    return {"status": "success", "message": "MFA has been disabled."}


async def list_user_sessions(db: AsyncSession, user_id: uuid.UUID):
    sessions = await crud_auth.get_user_sessions(db, user_id=user_id)
    return [
        {
            "id": str(s.id),
            "ip_address": s.ip_address,
            "user_agent": s.user_agent,
            "created_at": s.created_at.isoformat() if s.created_at else None,
            "last_active_at": s.last_active_at.isoformat() if s.last_active_at else None,
        }
        for s in sessions
    ]


async def revoke_user_session(db: AsyncSession, user_id: uuid.UUID, session_id: uuid.UUID) -> bool:
    success = await crud_auth.delete_session(db, user_id=user_id, session_id=session_id)
    if not success:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found or already revoked.")
    return True


async def get_user_login_history(db: AsyncSession, user_id: uuid.UUID, limit: int = 50):
    logs = await crud_auth.get_user_login_history(db, user_id=user_id, limit=limit)
    return [
        {
            "id": str(log.id),
            "action": log.action,
            "ip_address": log.ip_address,
            "user_agent": log.user_agent,
            "created_at": log.created_at.isoformat() if log.created_at else None,
        }
        for log in logs
    ]
