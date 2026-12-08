"""Tests for Wave 1.8 login failure lockout with exponential backoff."""

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
import uuid

import pytest
from fastapi import HTTPException

from core.security import get_password_hash
from schemas.auth import LoginRequest
from services import auth_service


@pytest.mark.asyncio
async def test_login_lockout_triggers_after_five_failures(monkeypatch: pytest.MonkeyPatch) -> None:
    store: dict[str, str] = {}

    class _FakeRedis:
        async def get(self, key: str):
            return store.get(key)

        async def set(self, key: str, value: str, ex: int | None = None):
            store[key] = value
            return True

        async def delete(self, key: str):
            store.pop(key, None)
            return 1

    monkeypatch.setattr(auth_service, "redis_client", _FakeRedis())
    fake_user = SimpleNamespace(
        id=uuid.uuid4(),
        email="lockout@example.com",
        password_hash=get_password_hash("CorrectPass123!"),
        is_active=True,
        role_id=None,
    )
    monkeypatch.setattr(auth_service.crud_user, "get_user_by_email", AsyncMock(return_value=fake_user))
    monkeypatch.setattr(auth_service.crud_auth, "log_audit_event", AsyncMock())

    db = MagicMock()
    bad_req = LoginRequest(email="lockout@example.com", password="WrongPassword!")

    for _ in range(5):
        with pytest.raises(HTTPException) as exc:
            await auth_service.authenticate(db, bad_req, ip_address="127.0.0.1")
        assert exc.value.status_code == 401

    # 6th attempt must be locked out with HTTP 429
    with pytest.raises(HTTPException) as exc:
        await auth_service.authenticate(db, bad_req, ip_address="127.0.0.1")
    assert exc.value.status_code == 429
