import pytest
from httpx import AsyncClient, ASGITransport
from main import app


@pytest.mark.asyncio
async def test_security_headers_middleware():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.get("/api/v1/health")
        headers = response.headers

        # Frame protection / Clickjacking
        assert headers.get("x-frame-options") == "DENY"
        assert "frame-ancestors 'none'" in headers.get("content-security-policy", "")

        # MIME-sniffing
        assert headers.get("x-content-type-options") == "nosniff"

        # Referrer Policy
        assert headers.get("referrer-policy") in ("no-referrer", "strict-origin-when-cross-origin")

        # Cache control
        assert "no-store" in headers.get("cache-control", "")
        assert "no-cache" in headers.get("cache-control", "")

        # Permissions Policy
        assert "camera=()" in headers.get("permissions-policy", "")
        assert "microphone=()" in headers.get("permissions-policy", "")


@pytest.mark.asyncio
async def test_auth_logout_clears_cookies():
    import uuid
    from unittest.mock import MagicMock, AsyncMock
    from db.models import User
    from api import deps

    fake_user = MagicMock(spec=User)
    fake_user.id = uuid.uuid4()
    fake_user.is_active = True
    mock_db = AsyncMock()

    app.dependency_overrides[deps.get_current_user] = lambda: fake_user
    app.dependency_overrides[deps.get_db] = lambda: mock_db
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post("/api/v1/auth/logout")
            assert response.status_code == 200

            # Verify Set-Cookie headers delete access and refresh cookies
            set_cookies = response.headers.get_list("set-cookie") if hasattr(response.headers, "get_list") else [response.headers.get("set-cookie", "")]
            set_cookies_str = " ".join(set_cookies)
            assert "access_token" in set_cookies_str
            assert "refresh_token" in set_cookies_str
    finally:
        app.dependency_overrides.pop(deps.get_current_user, None)
        app.dependency_overrides.pop(deps.get_db, None)


def test_vite_config_disables_production_sourcemaps():
    from pathlib import Path
    vite_config_path = Path(__file__).resolve().parent.parent.parent / "frontend" / "vite.config.ts"
    assert vite_config_path.exists(), "frontend/vite.config.ts must exist"

    content = vite_config_path.read_text(encoding="utf-8")
    assert "sourcemap: false" in content, "Production sourcemaps must be explicitly disabled in vite.config.ts"


def test_nginx_conf_includes_csp_and_frame_protection():
    from pathlib import Path
    nginx_conf_path = Path(__file__).resolve().parent.parent.parent / "frontend" / "nginx.conf"
    assert nginx_conf_path.exists(), "frontend/nginx.conf must exist"

    content = nginx_conf_path.read_text(encoding="utf-8")
    assert "Content-Security-Policy" in content
    assert "frame-ancestors 'none'" in content
    assert "X-Frame-Options \"DENY\"" in content
    assert "nosniff" in content
