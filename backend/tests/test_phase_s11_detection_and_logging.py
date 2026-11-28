import pytest
from httpx import AsyncClient, ASGITransport
from unittest.mock import patch

from main import app
from core.audit import log_security_event, scrub_metadata


def test_audit_log_scrubs_sensitive_keys():
    dirty_meta = {
        "user_email": "candidate@example.com",
        "password": "SuperSecretPassword123!",
        "access_token": "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9.dummy",
        "api_secret": "sec_1234567890",
        "candidate_phone": "+91-9876543210",
        "nested_dict": {
            "refresh_token": "ref_dummy_token_999",
            "safe_field": "interview_session_10",
        }
    }
    clean = scrub_metadata(dirty_meta)

    # Sensitive keys must be masked
    assert clean["password"] == "[REDACTED_CREDENTIAL]"
    assert clean["access_token"] == "[REDACTED_CREDENTIAL]"
    assert clean["api_secret"] == "[REDACTED_CREDENTIAL]"
    assert clean["nested_dict"]["refresh_token"] == "[REDACTED_CREDENTIAL]"

    # PII in values must be redacted
    assert "candidate@example.com" not in clean["user_email"]
    assert "[EMAIL_REDACTED]" in clean["user_email"]
    assert "9876543210" not in clean["candidate_phone"]
    assert "[PHONE_REDACTED]" in clean["candidate_phone"]

    # Safe fields must be retained
    assert clean["nested_dict"]["safe_field"] == "interview_session_10"


def test_audit_log_emits_structured_schema():
    event = log_security_event(
        action="AUTH_LOGIN_SUCCESS",
        outcome="SUCCESS",
        actor_id="usr_12345",
        actor_role="student",
        ip="203.0.113.195",
        user_agent="Mozilla/5.0",
        resource_type="session",
        resource_id="sess_abc",
        metadata={"login_method": "password_mfa"}
    )

    assert event["event_type"] == "SECURITY_AUDIT"
    assert event["action"] == "AUTH_LOGIN_SUCCESS"
    assert event["outcome"] == "SUCCESS"
    assert event["actor"]["id"] == "usr_12345"
    assert event["actor"]["role"] == "student"
    assert event["actor"]["ip"] == "203.0.113.195"
    assert event["resource"]["type"] == "session"
    assert event["metadata"]["login_method"] == "password_mfa"
    assert "timestamp" in event


@pytest.mark.asyncio
async def test_honeytoken_debug_endpoint_triggers_alert_and_returns_404():
    with patch("core.audit.audit_logger.info") as mock_audit:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            resp = await ac.get("/api/v1/internal/debug")
            assert resp.status_code == 404

            # Verify audit event emitted
            mock_audit.assert_called()
            call_kwargs = mock_audit.call_args[1]
            assert call_kwargs["action"] == "HONEYTOKEN_TRIGGERED"
            assert call_kwargs["resource_type"] == "honeytoken"


@pytest.mark.asyncio
async def test_honeytoken_admin_dump_endpoint_triggers_alert_and_returns_404():
    with patch("core.audit.audit_logger.info") as mock_audit:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            resp = await ac.post("/api/v1/admin/raw-dump")
            assert resp.status_code == 404

            # Verify audit event emitted
            mock_audit.assert_called()
            call_kwargs = mock_audit.call_args[1]
            assert call_kwargs["action"] == "HONEYTOKEN_TRIGGERED"
            assert call_kwargs["resource_type"] == "honeytoken"
