import pytest
import uuid
from unittest.mock import patch, MagicMock, AsyncMock
from httpx import AsyncClient, ASGITransport
from fastapi import status

from main import app
from core.config import settings
from schemas.auth import UserRegisterRequest
from services.auth_service import register_user


@pytest.mark.asyncio
async def test_maintenance_mode_rejects_application_requests():
    from db.session import get_db
    mock_db = AsyncMock()
    app.dependency_overrides[get_db] = lambda: mock_db
    try:
        with patch.object(settings, "MAINTENANCE_MODE", True):
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                # Health and root must remain operational
                resp_root = await ac.get("/")
                assert resp_root.status_code == 200

                resp_health = await ac.get("/health")
                assert resp_health.status_code == 200

                # Protected API endpoints must fail closed with 503
                resp_api = await ac.get("/api/v1/auth/me")
                assert resp_api.status_code == status.HTTP_503_SERVICE_UNAVAILABLE
                data = resp_api.json()
                assert data.get("code") == "MAINTENANCE_MODE"
                assert "maintenance" in data.get("message", "").lower()
    finally:
        app.dependency_overrides.pop(get_db, None)


@pytest.mark.asyncio
async def test_invite_only_signup_enforcement():
    mock_db = AsyncMock()
    mock_obj = UserRegisterRequest(
        email="newcomer@example.com",
        password="ValidPassword123!",
        role_name="User",
        invite_code=None,
    )

    with patch.object(settings, "INVITE_ONLY_SIGNUP", True):
        # Without invite code -> 403 Forbidden
        with pytest.raises(Exception) as exc_info:
            await register_user(mock_db, mock_obj)
        assert exc_info.value.status_code == status.HTTP_403_FORBIDDEN
        assert "invite-only" in exc_info.value.detail.lower()

        # With invalid invite code -> 403 Forbidden
        mock_obj.invite_code = "INVALID-CODE-999"
        with pytest.raises(Exception) as exc_info:
            await register_user(mock_db, mock_obj)
        assert exc_info.value.status_code == status.HTTP_403_FORBIDDEN

        # With valid invite code -> Passes invite check (fails at DB lookup if mock empty)
        mock_obj.invite_code = "VIREONIQ-BETA-2026"
        with patch("crud.crud_user.get_user_by_email", new_callable=AsyncMock) as mock_get_user, \
             patch("crud.crud_user.get_role_by_name", new_callable=AsyncMock) as mock_get_role, \
             patch("crud.crud_user.create_user", new_callable=AsyncMock) as mock_create_user, \
             patch("crud.crud_auth.log_audit_event", new_callable=AsyncMock):
            
            mock_get_user.return_value = None
            mock_role = MagicMock()
            mock_role.id = uuid.uuid4()
            mock_get_role.return_value = mock_role
            mock_user = MagicMock()
            mock_user.id = uuid.uuid4()
            mock_create_user.return_value = mock_user

            res = await register_user(mock_db, mock_obj)
            assert res == mock_user


@pytest.mark.asyncio
async def test_auth_sessions_list_and_revoke():
    fake_user_id = uuid.uuid4()
    mock_db = AsyncMock()
    
    mock_session = MagicMock()
    mock_session.id = uuid.uuid4()
    mock_session.ip_address = "192.0.2.1"
    mock_session.user_agent = "Mozilla/5.0 TestBrowser"
    mock_session.created_at = None
    mock_session.last_active_at = None

    with patch("crud.crud_auth.get_user_sessions", new_callable=AsyncMock) as mock_get_sessions, \
         patch("crud.crud_auth.delete_session", new_callable=AsyncMock) as mock_del_session:
        
        mock_get_sessions.return_value = [mock_session]
        mock_del_session.return_value = True

        from services.auth_service import list_user_sessions, revoke_user_session
        sessions = await list_user_sessions(mock_db, fake_user_id)
        assert len(sessions) == 1
        assert sessions[0]["id"] == str(mock_session.id)
        assert sessions[0]["ip_address"] == "192.0.2.1"

        res = await revoke_user_session(mock_db, fake_user_id, mock_session.id)
        assert res is True


@pytest.mark.asyncio
async def test_auth_login_history_query():
    fake_user_id = uuid.uuid4()
    mock_db = AsyncMock()

    mock_log = MagicMock()
    mock_log.id = uuid.uuid4()
    mock_log.action = "LOGIN_SUCCESS"
    mock_log.ip_address = "203.0.113.4"
    mock_log.user_agent = "Mobile App Client"
    mock_log.created_at = None

    with patch("crud.crud_auth.get_user_login_history", new_callable=AsyncMock) as mock_get_history:
        mock_get_history.return_value = [mock_log]

        from services.auth_service import get_user_login_history
        history = await get_user_login_history(mock_db, fake_user_id)
        assert len(history) == 1
        assert history[0]["action"] == "LOGIN_SUCCESS"
        assert history[0]["ip_address"] == "203.0.113.4"


@pytest.mark.asyncio
async def test_users_me_export_and_delete_endpoints():
    fake_user_id = uuid.uuid4()
    fake_user = MagicMock()
    fake_user.id = fake_user_id
    fake_user.is_active = True

    from api.deps import get_current_active_user, get_db

    app.dependency_overrides[get_current_active_user] = lambda: fake_user
    app.dependency_overrides[get_db] = lambda: AsyncMock()

    try:
        with patch("api.api_v1.endpoints.users.export_user_data", new_callable=AsyncMock) as mock_export, \
             patch("api.api_v1.endpoints.users.delete_user_account", new_callable=AsyncMock) as mock_delete:
            
            mock_export.return_value = {
                "export_metadata": {"user_id": str(fake_user_id), "gdpr_compliant": True},
                "skills": [],
                "profile": {},
            }
            mock_delete.return_value = {"status": "ACCOUNT_DELETED"}

            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                # Test Data Export
                resp_export = await ac.get("/api/v1/users/me/export")
                assert resp_export.status_code == 200
                assert resp_export.json()["export_metadata"]["gdpr_compliant"] is True

                # Test Account Deletion
                resp_del = await ac.delete("/api/v1/users/me/delete")
                assert resp_del.status_code == 200
                assert "purged" in resp_del.json()["message"].lower()
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_abuse_report_endpoint():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # Valid abuse report
        payload = {
            "category": "harassment",
            "target_type": "user",
            "target_id": "bad_actor_uuid_123",
            "details": "This user repeatedly sent spam messages violating code of conduct.",
            "reporter_email": "reporter@example.com",
        }
        with patch("api.api_v1.endpoints.abuse.log_security_event") as mock_audit:
            resp = await ac.post("/api/v1/abuse/report", json=payload)
            assert resp.status_code == status.HTTP_202_ACCEPTED
            data = resp.json()
            assert data["status"] == "received"
            assert data["ticket_id"].startswith("ABUSE-")
            assert mock_audit.called

        # Invalid short details (< 10 chars) rejected by Pydantic
        bad_payload = {
            "category": "spam",
            "target_type": "user",
            "target_id": "123",
            "details": "short",
        }
        bad_resp = await ac.post("/api/v1/abuse/report", json=bad_payload)
        assert bad_resp.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
