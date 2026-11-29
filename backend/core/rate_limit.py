"""
Rate Limiting & Abuse Prevention Controls
Provides proxy-aware key generation (per-user after auth, per-IP before auth)
and standardized 429 Retry-After response handling.
"""
from fastapi import Request, Response
from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from core.config import settings
from core.proxy import get_trusted_client_ip


def rate_limit_key_func(request: Request) -> str:
    """
    Identifies client for rate limiting.
    If authenticated (user attached to request state), returns user ID.
    Otherwise, extracts verified proxy client IP.
    """
    user = getattr(request.state, "user", None)
    if user and hasattr(user, "id"):
        return f"user:{user.id}"

    auth_header = request.headers.get("authorization", "")
    if auth_header.startswith("Bearer "):
        token = auth_header[7:].strip()
        if len(token) > 16:
            return f"token:{token[-16:]}"

    client_ip = get_trusted_client_ip(request)
    return f"ip:{client_ip}"


def rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded) -> Response:
    """
    Generates consistent HTTP 429 Too Many Requests response with standard Retry-After header.
    """
    headers = {
        "Retry-After": "60",
        "X-RateLimit-Exceeded": "true",
    }
    return JSONResponse(
        status_code=429,
        content={
            "detail": "Rate limit exceeded. Please wait before making more requests.",
            "error_code": "RATE_LIMIT_EXCEEDED",
            "retry_after_seconds": 60,
        },
        headers=headers,
    )


_limiter_storage = settings.REDIS_URL if settings.is_production else "memory://"
limiter = Limiter(
    key_func=rate_limit_key_func,
    default_limits=["120/minute", "2000/hour"],
    storage_uri=_limiter_storage,
)
