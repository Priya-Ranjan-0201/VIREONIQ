import uuid
from fastapi import Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordBearer
from jwt.exceptions import PyJWTError
from sqlalchemy.ext.asyncio import AsyncSession

from core.config import settings
from core.security import decode_token
from core.redis import redis_client
from db.session import get_db
from crud import crud_user
from db.models import User

from typing import Callable, Iterable, Optional

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.API_V1_STR}/auth/login")
oauth2_scheme_optional = OAuth2PasswordBearer(tokenUrl=f"{settings.API_V1_STR}/auth/login", auto_error=False)


def user_has_role(user: User, allowed_roles: Iterable[str]) -> bool:
    """Case-insensitive role check against allowed role names."""
    if not user or not user.role or not user.role.name:
        return False
    allowed = {r.strip().lower() for r in allowed_roles}
    return user.role.name.strip().lower() in allowed


def require_roles(allowed_roles: Iterable[str], error_detail: Optional[str] = None) -> Callable:
    """Dependency factory enforcing case-insensitive RBAC role membership."""
    allowed_set = tuple(r.strip().lower() for r in allowed_roles)

    async def _dependency(current_user: User = Depends(get_current_active_user)) -> User:
        if not user_has_role(current_user, allowed_set):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=error_detail or "Access denied: insufficient role privileges.",
            )
        return current_user

    return _dependency

async def get_optional_current_user(
    db: AsyncSession = Depends(get_db),
    token: Optional[str] = Depends(oauth2_scheme_optional)
) -> Optional[User]:
    """
    Optionally extracts and validates the user JWT token without throwing 401 if absent.
    """
    if not token:
        return None
    try:
        payload = decode_token(token)
        user_id_str = payload.get("sub")
        token_type = payload.get("type")
        if not isinstance(user_id_str, str) or not user_id_str or token_type != "access":
            return None
        user_id = uuid.UUID(user_id_str)
        return await crud_user.get_user_by_id(db, user_id=user_id)
    except Exception:
        return None

async def get_current_user(
    request: Request,
    db: AsyncSession = Depends(get_db),
    bearer_token: Optional[str] = Depends(oauth2_scheme_optional)
) -> User:
    """
    Extract, decode, and validate the JWT access token from the authorization header or access_token cookie.
    Checks the blacklist in Redis to ensure the token has not been revoked.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    token = bearer_token or request.cookies.get("access_token")
    if not token:
        raise credentials_exception
    try:
        payload = decode_token(token)
        user_id_str = payload.get("sub")
        jti = payload.get("jti")
        token_type = payload.get("type")
        iat = payload.get("iat")
        
        if not isinstance(user_id_str, str) or not user_id_str or token_type != "access":
            raise credentials_exception
        
        if jti:
            is_blacklisted = await redis_client.get(f"blacklist:{jti}")
            if is_blacklisted:
                raise credentials_exception
        
        # Check if user has had all active sessions revoked
        revoked_before_raw = await redis_client.get(f"user_session_revoked_before:{user_id_str}")
        if revoked_before_raw:
            try:
                revoked_before = int(revoked_before_raw)
                if iat is None or int(iat) <= revoked_before:
                    raise credentials_exception
            except (ValueError, TypeError):
                pass
                
        user_id = uuid.UUID(user_id_str)
    except (PyJWTError, ValueError):
        raise credentials_exception
        
    user = await crud_user.get_user_by_id(db, user_id=user_id)
    if user is None:
        raise credentials_exception
    return user

async def get_current_active_user(
    current_user: User = Depends(get_current_user),
) -> User:
    """
    Verifies that the retrieved user is active.
    """
    if not current_user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user

async def get_current_recruiter_user(
    current_user: User = Depends(get_current_active_user)
) -> User:
    """
    Validates that the logged-in user is a Recruiter or Admin.
    """
    if not user_has_role(current_user, ["recruiter", "admin", "recruiter_admin"]):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Recruiter or Admin role required."
        )
    return current_user

async def get_current_faculty_or_admin(
    current_user: User = Depends(get_current_active_user)
) -> User:
    """
    Validates that the logged-in user is a Faculty, College Admin, or Platform Admin.
    """
    if not user_has_role(current_user, ["faculty", "college_admin", "admin"]):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Faculty or College Admin role required."
        )
    return current_user


async def require_verified_email(
    current_user: User = Depends(get_current_active_user)
) -> User:
    """
    Enforces that the user has verified their email address before accessing sensitive resources.
    """
    if not (getattr(current_user, "is_email_verified", False) or getattr(current_user, "is_verified", False)):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Email verification required before accessing this sensitive operation."
        )
    return current_user


