import pytest
from unittest.mock import patch, MagicMock
from fastapi import Request
from fastapi.responses import JSONResponse

from core.ssrf import validate_url_against_ssrf
from core.json_security import check_json_depth, safe_json_loads
from services.resume_parser import parse_pdf, MAX_PDF_PAGES
from core.config import settings
from main import global_exception_handler


def test_ssrf_blocks_private_and_loopback_ips():
    blocked_urls = [
        "http://127.0.0.1/admin",
        "http://localhost:8000/metrics",
        "http://10.0.0.1/secret",
        "http://172.16.0.5/api",
        "http://192.168.1.100/config",
        "http://169.254.169.254/latest/meta-data/",
        "http://metadata.google.internal/computeMetadata/v1/",
        "file:///etc/passwd",
        "ftp://internal.repo/data",
        "gopher://127.0.0.1:6379/_INFO",
    ]
    for url in blocked_urls:
        is_valid, msg = validate_url_against_ssrf(url)
        assert not is_valid, f"Expected {url} to be blocked by SSRF protection, but passed: {msg}"


def test_ssrf_allows_public_urls():
    import socket
    allowed_urls = [
        "https://api.github.com/webhooks",
        "https://hooks.slack.com/services/T00/B00/X00",
        "https://example.com/webhook-listener",
    ]
    fake_public_dns = [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443))]
    with patch("core.ssrf.socket.getaddrinfo", return_value=fake_public_dns):
        for url in allowed_urls:
            is_valid, msg = validate_url_against_ssrf(url)
            assert is_valid, f"Expected {url} to be allowed, but failed: {msg}"


def test_json_depth_limit_enforced():
    # 1. Normal shallow JSON should pass
    shallow_obj = {"a": {"b": {"c": [1, 2, 3]}}}
    check_json_depth(shallow_obj)

    # 2. Deeply nested JSON bomb (> 10 levels) must raise ValueError
    deep_obj = "value"
    for _ in range(12):
        deep_obj = {"nested": deep_obj}

    with pytest.raises(ValueError, match="exceeded maximum allowed limit"):
        check_json_depth(deep_obj, max_depth=10)

    # 3. safe_json_loads with deep payload raises ValueError
    import json
    deep_json_str = json.dumps(deep_obj)
    with pytest.raises(ValueError, match="exceeded maximum allowed limit"):
        safe_json_loads(deep_json_str, max_depth=10)


def test_pdf_parser_rejects_excessive_pages():
    import fitz

    # Generate a PDF with MAX_PDF_PAGES + 2 pages
    doc = fitz.open()
    for i in range(MAX_PDF_PAGES + 2):
        page = doc.new_page()
        page.insert_text((50, 50), f"Page {i+1} dummy content")
    pdf_bytes = doc.write()
    doc.close()

    with pytest.raises(ValueError, match="exceeds maximum page limit"):
        parse_pdf(pdf_bytes)


def test_pdf_parser_handles_normal_resume():
    import fitz

    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((50, 50), "John Doe\nSoftware Engineer\nExperience at Tech Corp.")
    pdf_bytes = doc.write()
    doc.close()

    extracted = parse_pdf(pdf_bytes)
    assert "John Doe" in extracted
    assert "Software Engineer" in extracted


@pytest.mark.asyncio
async def test_global_exception_handler_masks_internals_in_production():
    mock_request = MagicMock(spec=Request)
    mock_request.url.path = "/api/v1/confidential-endpoint"
    mock_request.method = "POST"
    mock_request.state = MagicMock()
    mock_request.state.request_id = "req_sec_test_12345"

    sensitive_exception = RuntimeError("Postgres connection string postgresql://admin:supersecret@db:5432 failed")

    with patch.object(settings, "ENVIRONMENT", "production"):
        response: JSONResponse = await global_exception_handler(mock_request, sensitive_exception)
        assert response.status_code == 500
        body = response.body.decode("utf-8")
        assert "supersecret" not in body
        assert "postgresql://" not in body
        assert "An internal error occurred" in body
        assert "req_sec_test_12345" in body
