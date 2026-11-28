import pytest
from unittest.mock import patch, MagicMock
from httpx import AsyncClient, ASGITransport
from fastapi import status

from main import app
from core.config import settings
from db.models import User
from api.deps import get_current_active_user
from services.code_execution_service import (
    submit_code_for_execution,
    analyze_python_ast_complexity,
)


@pytest.mark.asyncio
async def test_code_execution_disabled_by_policy_returns_503():
    fake_user = MagicMock(spec=User)
    fake_user.id = "00000000-0000-0000-0000-000000000001"
    fake_user.is_active = True

    app.dependency_overrides[get_current_active_user] = lambda: fake_user
    try:
        with patch.object(settings, "ENABLE_SERVER_CODE_EXECUTION", False):
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                resp = await ac.post(
                    "/api/v1/code/execute",
                    json={"code": "print('hello')", "language": "python"}
                )
                assert resp.status_code == status.HTTP_503_SERVICE_UNAVAILABLE
                data = resp.json()
                assert "disabled by security policy" in data["detail"]
    finally:
        app.dependency_overrides.pop(get_current_active_user, None)


@pytest.mark.asyncio
async def test_code_submission_size_limit():
    fake_user = MagicMock(spec=User)
    fake_user.id = "00000000-0000-0000-0000-000000000001"
    fake_user.is_active = True

    app.dependency_overrides[get_current_active_user] = lambda: fake_user
    try:
        oversized_code = "# dummy code\n" * 6000  # > 64 KB
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            resp = await ac.post(
                "/api/v1/code/execute",
                json={"code": oversized_code, "language": "python"}
            )
            assert resp.status_code == status.HTTP_400_BAD_REQUEST
            data = resp.json()
            assert "exceeds maximum limit" in data["detail"]
    finally:
        app.dependency_overrides.pop(get_current_active_user, None)


@pytest.mark.asyncio
async def test_sandbox_unreachable_fails_closed():
    # Calling submit_code_for_execution against non-existent runner port
    with patch.object(settings, "JUDGE0_API_URL", "http://127.0.0.1:59999"):
        result = await submit_code_for_execution("print('testing')", "python")
        assert not result.passed
        assert result.status_id == 13
        assert "unavailable or unreachable" in result.stderr


def test_ast_complexity_analyzer_handles_syntax_errors():
    broken_code = "def invalid_python(: print('fail')"
    analysis = analyze_python_ast_complexity(broken_code)
    assert analysis.time_complexity_static == "Syntax Error"
    assert "syntax error" in analysis.reasoning.lower()


def test_ast_complexity_analyzer_quadratic_detection():
    nested_loops = """
def bubble_sort(arr):
    n = len(arr)
    for i in range(n):
        for j in range(0, n - i - 1):
            if arr[j] > arr[j + 1]:
                arr[j], arr[j + 1] = arr[j + 1], arr[j]
    return arr
"""
    analysis = analyze_python_ast_complexity(nested_loops)
    assert analysis.time_complexity_static == "O(N^2)"
    assert any("Quadratic" in b for b in analysis.potential_bottlenecks)
