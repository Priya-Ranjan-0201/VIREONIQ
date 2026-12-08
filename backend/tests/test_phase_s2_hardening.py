import pytest
import io
from unittest.mock import patch
from fastapi import Request, HTTPException, UploadFile
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession

from main import app
from core.config import settings
from core.proxy import get_trusted_client_ip
from core.rate_limit import limiter
from core.redis import SafeRedis
from core.qdrant import init_qdrant_client
from db.session import get_db
from services.resume_service import read_and_validate_file_stream


def test_proxy_ip_spoofing_defense():
    """Proves untrusted socket peers cannot evade rate limits or spoof IPs via X-Forwarded-For."""
    # 1. Untrusted peer IP attempting to spoof client IP
    untrusted_scope = {
        "type": "http",
        "client": ("198.51.100.22", 50000),
        "headers": [(b"x-forwarded-for", b"203.0.113.10")],
    }
    req_untrusted = Request(untrusted_scope)
    extracted_ip = get_trusted_client_ip(req_untrusted)
    assert extracted_ip == "198.51.100.22", "Must ignore X-Forwarded-For from untrusted peer"

    # 2. Trusted internal proxy forwards valid client IP
    trusted_scope = {
        "type": "http",
        "client": ("127.0.0.1", 50000),
        "headers": [(b"x-forwarded-for", b"203.0.113.10, 10.0.0.1")],
    }
    req_trusted = Request(trusted_scope)
    extracted_trusted_ip = get_trusted_client_ip(req_trusted)
    assert extracted_trusted_ip == "203.0.113.10", "Must extract real client IP when forwarded by trusted proxy"

    # 3. Cloudflare CF-Connecting-IP via trusted proxy
    cf_scope = {
        "type": "http",
        "client": ("127.0.0.1", 50000),
        "headers": [
            (b"cf-connecting-ip", b"198.51.100.55"),
            (b"x-forwarded-for", b"1.1.1.1"),
        ],
    }
    req_cf = Request(cf_scope)
    assert get_trusted_client_ip(req_cf) == "198.51.100.55"


def test_fail_closed_production_redis():
    """Proves SafeRedis fails closed in production instead of silently degrading to in-memory dictionaries."""
    with patch.object(settings, "ENVIRONMENT", "production"):
        redis_wrapper = SafeRedis("redis://invalid-host-that-does-not-exist:6379")
        redis_wrapper._disabled_until = 9999999999.0

        # Attempting operation must raise ConnectionError in production
        with pytest.raises(ConnectionError, match="Silent in-memory mock fallback is forbidden"):
            redis_wrapper._trip_circuit("set", Exception("Connection refused"))


def test_fail_closed_production_qdrant():
    """Proves Qdrant client initialization refuses mock fallbacks when running in production."""
    with patch.object(settings, "ENVIRONMENT", "production"):
        with patch.object(settings, "QDRANT_URL", "http://non-existent-qdrant-cluster:6333"):
            with pytest.raises(ConnectionError, match="Silent mock fallback is forbidden"):
                init_qdrant_client()


@pytest.mark.asyncio
async def test_upload_magic_byte_validation_pdf():
    """Proves valid PDF header is accepted by stream validator."""
    valid_pdf_content = b"%PDF-1.7\n1 0 obj\n<<>>\nendobj\ntrailer\n<<>>\n%%EOF"
    upload = UploadFile(
        filename="test_resume.pdf",
        file=io.BytesIO(valid_pdf_content),
        headers={"content-type": "application/pdf"}
    )
    bytes_out, mime = await read_and_validate_file_stream(upload)
    assert mime == "application/pdf"
    assert bytes_out == valid_pdf_content


@pytest.mark.asyncio
async def test_upload_magic_byte_rejection_executable_polyglot():
    """Proves non-PDF/DOCX content with spoofed filename/content-type is rejected."""
    fake_exe_content = b"MZ\x90\x00\x03\x00\x00\x00\x04\x00\x00\x00\xff\xff\x00\x00"
    upload = UploadFile(
        filename="resume.pdf",  # Spoofed extension
        file=io.BytesIO(fake_exe_content),
        headers={"content-type": "application/pdf"}  # Spoofed MIME
    )
    with pytest.raises(HTTPException) as exc_info:
        await read_and_validate_file_stream(upload)
    assert exc_info.value.status_code == 400
    assert "Only PDF and DOCX files are allowed" in exc_info.value.detail


@pytest.mark.asyncio
async def test_upload_stream_hard_byte_limit_exceeded():
    """Proves files exceeding 5MB are rejected early with HTTP 413."""
    oversized_content = b"A" * (5 * 1024 * 1024 + 1024)
    upload = UploadFile(
        filename="oversized.pdf",
        file=io.BytesIO(oversized_content),
        headers={"content-type": "application/pdf"}
    )
    with pytest.raises(HTTPException) as exc_info:
        await read_and_validate_file_stream(upload)
    assert exc_info.value.status_code == 413
    assert "exceeds the 5MB limit" in exc_info.value.detail


@pytest.mark.asyncio
async def test_rate_limiting_decorator_returns_429(db_session: AsyncSession):
    """Proves repeated rapid requests to throttled auth endpoint trigger HTTP 429 with Retry-After header."""
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    rate_test_headers = {"X-Forwarded-For": "198.51.100.99"}
    try:
        responses = []
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            for _ in range(7):
                r = await ac.post(
                    "/api/v1/auth/login",
                    json={"email": "nonexistent_rate_test@example.com", "password": "WrongPassword123!"},
                    headers=rate_test_headers,
                )
                responses.append(r.status_code)

            # Within 7 rapid requests under 5/minute limit, at least one request must receive HTTP 429
            assert 429 in responses, f"Expected 429 in response status codes, got: {responses}"
            for _ in range(3):
                r_exceeded = await ac.post(
                    "/api/v1/auth/login",
                    json={"email": "nonexistent_rate_test@example.com", "password": "WrongPassword123!"},
                    headers=rate_test_headers,
                )
                if r_exceeded.status_code == 429:
                    assert "Retry-After" in r_exceeded.headers
                    assert r_exceeded.json()["error_code"] == "RATE_LIMIT_EXCEEDED"
                    break
    finally:
        app.dependency_overrides.pop(get_db, None)
        limiter._storage.reset()
