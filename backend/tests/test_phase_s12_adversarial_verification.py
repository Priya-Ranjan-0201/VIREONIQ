import pytest
import time
from unittest.mock import patch, MagicMock, AsyncMock
from jose import jwt
from fastapi import HTTPException, status

from core.security import decode_token, create_access_token
from core.config import settings
from core.proxy import get_trusted_client_ip
from services.resume_service import read_and_validate_file_stream
from core.redis import SafeRedis
from core.qdrant import init_qdrant_client


def test_dependency_down_fails_closed_redis():
    with patch.object(settings, "ENVIRONMENT", "production"), \
         patch("redis.asyncio.from_url", side_effect=ConnectionRefusedError("Simulated Redis down")):
        with pytest.raises(ConnectionError, match="Redis initialization failed in production"):
            SafeRedis("redis://127.0.0.1:6379/0")


def test_dependency_down_fails_closed_qdrant():
    with patch.object(settings, "ENVIRONMENT", "production"), \
         patch("qdrant_client.QdrantClient", side_effect=Exception("Simulated Qdrant cluster down")):
        with pytest.raises(ConnectionError, match="Qdrant vector engine connection failed in production"):
            init_qdrant_client()


def test_jwt_none_algorithm_attack_rejected():
    # Construct attack token with alg=none
    header = {"alg": "none", "typ": "JWT"}
    payload = {"sub": "attacker_admin", "exp": int(time.time()) + 3600, "type": "access"}
    import base64
    import json
    h_b64 = base64.urlsafe_b64encode(json.dumps(header).encode()).decode().rstrip("=")
    p_b64 = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
    forged_token = f"{h_b64}.{p_b64}."

    with pytest.raises(Exception):
        decode_token(forged_token)


def test_jwt_tampered_payload_rejected():
    valid_token = create_access_token("legit_user", jti="test-jti-tamper-123")
    parts = valid_token.split(".")
    assert len(parts) == 3

    # Tamper payload
    tampered_payload = base64_url_encode(b'{"sub": "escalated_admin", "exp": 9999999999, "type": "access"}')
    tampered_token = f"{parts[0]}.{tampered_payload}.{parts[2]}"

    with pytest.raises(Exception):
        decode_token(tampered_token)


def test_jwt_expired_token_rejected():
    from core.security import get_private_key
    expired_payload = {
        "sub": "expired_user",
        "exp": int(time.time()) - 3600,  # Expired 1 hour ago
        "type": "access"
    }
    expired_token = jwt.encode(expired_payload, get_private_key(), algorithm="RS256")

    with pytest.raises(Exception):
        decode_token(expired_token)


@pytest.mark.asyncio
async def test_upload_fuzzing_rejects_corrupted_file():
    mock_upload = MagicMock()
    mock_upload.filename = "corrupted.pdf"
    mock_upload.headers = {"content-type": "application/pdf"}
    # Malformed garbage bytes (neither PDF nor DOCX magic bytes)
    mock_upload.read = AsyncMock(side_effect=[b"\x00\x01\x02\x03\x04\x05GARBAGE_PAYLOAD", b""])

    with pytest.raises(HTTPException) as exc_info:
        await read_and_validate_file_stream(mock_upload)

    assert exc_info.value.status_code == status.HTTP_400_BAD_REQUEST
    assert "Only PDF and DOCX files are allowed" in exc_info.value.detail


def test_untrusted_proxy_spoofed_ip_does_not_evade_rate_limiter():
    mock_request = MagicMock()
    mock_request.client.host = "198.51.100.25"  # Untrusted client socket
    # Attacker attempts to spoof Cloudflare / Proxy headers to evade IP rate limit
    mock_request.headers = {
        "x-forwarded-for": "8.8.8.8, 1.1.1.1",
        "cf-connecting-ip": "8.8.8.8",
    }

    # Only loopback and private proxies are in default TRUSTED_PROXIES
    resolved_ip = get_trusted_client_ip(mock_request)
    # Must ignore spoofed headers and pin to actual socket host
    assert resolved_ip == "198.51.100.25"


def base64_url_encode(data: bytes) -> str:
    import base64
    return base64.urlsafe_b64encode(data).decode().rstrip("=")
