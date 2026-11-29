import uuid
import time
import pytest
from httpx import AsyncClient, ASGITransport
from datetime import datetime, timedelta, timezone
from sqlalchemy.ext.asyncio import AsyncSession

from main import app
from core.config import settings
from db.session import get_db
from core.security import (
    create_access_token,
    create_password_reset_token,
    decode_password_reset_token,
    create_mfa_token,
    decode_mfa_token,
    get_password_hash
)
from core.mfa import (
    generate_totp_secret,
    get_totp_token,
    verify_totp_token,
    generate_backup_codes,
    verify_and_burn_backup_code
)
from core.redis import redis_client
from db.models import User, Role


@pytest.mark.asyncio
async def test_mfa_rfc6238_totp_generation_and_verification():
    """Verify standard RFC 6238 TOTP algorithm with +/- 30s clock skew window."""
    secret = generate_totp_secret()
    assert len(secret) >= 32
    
    # Current time token
    current_token = get_totp_token(secret)
    assert len(current_token) == 6
    assert current_token.isdigit()
    assert verify_totp_token(secret, current_token) is True
    
    # Clock skew tests (offset by 30s in past and future)
    past_token = get_totp_token(secret, for_time=time.time() - 30)
    future_token = get_totp_token(secret, for_time=time.time() + 30)
    far_future_token = get_totp_token(secret, for_time=time.time() + 120)
    
    assert verify_totp_token(secret, past_token, window=1) is True
    assert verify_totp_token(secret, future_token, window=1) is True
    # 2 minutes away exceeds window=1
    assert verify_totp_token(secret, far_future_token, window=1) is False
    # Invalid strings
    assert verify_totp_token(secret, "abc123") is False
    assert verify_totp_token(secret, "") is False


@pytest.mark.asyncio
async def test_mfa_backup_codes_generation_and_single_use_burn():
    """Verify that backup codes are generated, hashed with Argon2id, and burned upon first use."""
    plain_codes, hashed_codes = generate_backup_codes(8)
    assert len(plain_codes) == 8
    assert len(hashed_codes) == 8
    
    target_code = plain_codes[2]
    # First use: successfully matches and burns code from list
    matched, remaining = verify_and_burn_backup_code(target_code, hashed_codes)
    assert matched is True
    assert len(remaining) == 7
    
    # Second use: target_code is already burned, must fail
    matched_again, remaining_again = verify_and_burn_backup_code(target_code, remaining)
    assert matched_again is False
    assert len(remaining_again) == 7


@pytest.mark.asyncio
async def test_mfa_lockout_after_five_failed_attempts(db_session: AsyncSession, test_user: User):
    """Verify that 5 failed MFA verification attempts locks out the account with HTTP 429."""
    async def override_get_db():
        yield db_session
    app.dependency_overrides[get_db] = override_get_db

    user_id = test_user.id
    secret = generate_totp_secret()
    try:
        await redis_client.set(f"user_mfa:{user_id}", '{"secret": "' + secret + '", "backup_codes": []}')
        await redis_client.set(f"user_mfa_enabled:{user_id}", "true")
        await redis_client.delete(f"mfa_attempts:{user_id}")
        
        mfa_token = create_mfa_token(subject=user_id, email=test_user.email, role="student")
        
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            # Submit 5 wrong codes
            for attempt in range(1, 6):
                resp = await ac.post(
                    f"{settings.API_V1_STR}/auth/mfa/verify",
                    json={"mfa_token": mfa_token, "code": "000000"}
                )
                if attempt < 5:
                    assert resp.status_code == 401
                    assert "attempt(s) remaining" in resp.json()["detail"]
                else:
                    assert resp.status_code == 401
                    
            # 6th attempt must be locked out with HTTP 429
            resp_lockout = await ac.post(
                f"{settings.API_V1_STR}/auth/mfa/verify",
                json={"mfa_token": mfa_token, "code": "000000"}
            )
            assert resp_lockout.status_code == 429
            assert "locked out" in resp_lockout.json()["detail"].lower()
    finally:
        app.dependency_overrides.clear()
        await redis_client.delete(f"mfa_attempts:{user_id}")
        await redis_client.delete(f"user_mfa:{user_id}")
        await redis_client.delete(f"user_mfa_enabled:{user_id}")


@pytest.mark.asyncio
async def test_password_reset_token_expiration_under_fifteen_minutes():
    """Verify password reset tokens expire in <= 15 minutes and include JTI."""
    token = create_password_reset_token(subject=uuid.uuid4(), email="student@vireoniq.com")
    payload = decode_password_reset_token(token)
    
    assert payload["purpose"] == "password_reset"
    assert "jti" in payload
    assert payload["exp"] - payload["iat"] <= 900  # <= 15 minutes (900 seconds)


@pytest.mark.asyncio
async def test_password_reset_single_use_and_immediate_session_revocation(db_session: AsyncSession, test_user: User):
    """
    Verify:
    1. Reset token is strictly single-use (2nd use fails 400).
    2. Active sessions prior to password reset are immediately revoked with HTTP 401.
    """
    async def override_get_db():
        yield db_session
    app.dependency_overrides[get_db] = override_get_db

    user_id = test_user.id
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            # 1. Create an active session token before password reset
            old_access_token = create_access_token(subject=user_id, jti=str(uuid.uuid4()))
            
            # Confirm old session works
            resp_before = await ac.get(
                f"{settings.API_V1_STR}/auth/me",
                headers={"Authorization": f"Bearer {old_access_token}"}
            )
            assert resp_before.status_code == 200
            
            # 2. Issue a password reset token
            reset_token = create_password_reset_token(subject=user_id, email=test_user.email)
            payload = decode_password_reset_token(reset_token)
            jti = payload["jti"]
            
            # 3. Redeem the reset token with a new strong password
            new_password = "NewStrongPassword2026!"
            resp_reset = await ac.post(
                f"{settings.API_V1_STR}/auth/reset-password",
                json={"token": reset_token, "new_password": new_password}
            )
            assert resp_reset.status_code == 200
            assert "successfully updated" in resp_reset.json()["message"].lower()
            
            # 4. Immediate Session Revocation Check: old token must immediately fail with HTTP 401
            resp_after = await ac.get(
                f"{settings.API_V1_STR}/auth/me",
                headers={"Authorization": f"Bearer {old_access_token}"}
            )
            assert resp_after.status_code == 401
            
            # 5. Single-use check: Trying to reuse the same reset token must fail with HTTP 400
            resp_reuse = await ac.post(
                f"{settings.API_V1_STR}/auth/reset-password",
                json={"token": reset_token, "new_password": "AnotherPassword2026!"}
            )
            assert resp_reuse.status_code == 400
            assert "already been used" in resp_reuse.json()["detail"].lower()
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_email_verification_dependency_blocks_unverified_user():
    """Verify require_verified_email dependency rejects unverified users with HTTP 403."""
    from api.deps import require_verified_email
    from fastapi import HTTPException
    
    unverified_user = User(
        id=uuid.uuid4(),
        email="unverified@vireoniq.com",
        is_email_verified=False,
        is_active=True
    )
    with pytest.raises(HTTPException) as exc_info:
        await require_verified_email(unverified_user)
    assert exc_info.value.status_code == 403
    assert "Email verification required" in exc_info.value.detail

    verified_user = User(
        id=uuid.uuid4(),
        email="verified@vireoniq.com",
        is_email_verified=True,
        is_active=True
    )
    passed_user = await require_verified_email(verified_user)
    assert passed_user.id == verified_user.id


@pytest.mark.asyncio
async def test_rbac_authorization_matrix_unauthenticated_and_student_forbidden(db_session: AsyncSession, test_user: User):
    """
    Verify:
    1. Anonymous access to admin endpoints returns 401.
    2. Student role accessing admin endpoints returns 403.
    """
    async def override_get_db():
        yield db_session
    app.dependency_overrides[get_db] = override_get_db

    admin_endpoint = f"{settings.API_V1_STR}/admin/metrics"
    
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            # 1. Anonymous request -> 401
            resp_anon = await ac.get(admin_endpoint)
            assert resp_anon.status_code == 401
            
            # 2. Student request -> 403
            student_token = create_access_token(subject=test_user.id, jti=str(uuid.uuid4()))
            resp_student = await ac.get(
                admin_endpoint,
                headers={"Authorization": f"Bearer {student_token}"}
            )
            assert resp_student.status_code == 403
            assert "insufficient" in resp_student.json()["detail"].lower() or "denied" in resp_student.json()["detail"].lower()
    finally:
        app.dependency_overrides.clear()
