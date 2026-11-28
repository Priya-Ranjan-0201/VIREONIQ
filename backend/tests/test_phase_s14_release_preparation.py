import os
import re
import pytest
from unittest.mock import patch, MagicMock


def test_docker_compose_prod_security():
    compose_path = os.path.join(os.path.dirname(__file__), "..", "..", "deploy", "docker-compose.prod.yml")
    assert os.path.exists(compose_path), "deploy/docker-compose.prod.yml must exist"

    with open(compose_path, "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Zero exposed database ports to host
    assert "5432:5432" not in content, "Postgres port 5432 must not be bound to host"
    assert "6379:6379" not in content, "Redis port 6379 must not be bound to host"
    assert "6333:6333" not in content, "Qdrant port 6333 must not be bound to host"

    # 2. Healthchecks configured for core dependencies
    assert "healthcheck:" in content, "Healthchecks must be defined"
    assert "pg_isready" in content, "PostgreSQL healthcheck required"
    assert "redis-cli" in content, "Redis healthcheck required"

    # 3. Dedicated internal network
    assert "internal: true" in content, "Internal network isolation required"

    # 4. Read-only secrets volume
    assert ":ro" in content, "Secrets mount must be read-only"


def test_nginx_reverse_proxy_conf_security():
    conf_path = os.path.join(os.path.dirname(__file__), "..", "..", "deploy", "nginx.reverse-proxy.conf")
    assert os.path.exists(conf_path), "deploy/nginx.reverse-proxy.conf must exist"

    with open(conf_path, "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Modern TLS only (TLSv1.2, TLSv1.3)
    assert "TLSv1.2 TLSv1.3" in content
    assert "TLSv1.0" not in content
    assert "TLSv1.1" not in content

    # 2. Rate limiting zones configured
    assert "limit_req_zone" in content
    assert "auth_burst_limit" in content

    # 3. Security headers enforced
    assert "X-Frame-Options \"DENY\"" in content
    assert "X-Content-Type-Options \"nosniff\"" in content
    assert "Strict-Transport-Security" in content
    assert "Content-Security-Policy" in content

    # 4. Server tokens disabled (version hiding)
    assert "server_tokens off;" in content


def test_smoke_test_script_syntax():
    import sys
    repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    if repo_root not in sys.path:
        sys.path.insert(0, repo_root)
    smoke_path = os.path.join(repo_root, "deploy", "smoke_test.py")
    assert os.path.exists(smoke_path), "deploy/smoke_test.py must exist"

    import deploy.smoke_test as st
    assert hasattr(st, "run_smoke_tests")
    assert hasattr(st, "test_endpoint")
    assert "x-frame-options" in st.REQUIRED_SECURITY_HEADERS
    assert "content-security-policy" in st.REQUIRED_SECURITY_HEADERS


def test_backup_and_rollback_scripts_syntax():
    deploy_dir = os.path.join(os.path.dirname(__file__), "..", "..", "deploy")
    backup_sh = os.path.join(deploy_dir, "backup_restore.sh")
    rollback_sh = os.path.join(deploy_dir, "rollback.sh")

    assert os.path.exists(backup_sh)
    assert os.path.exists(rollback_sh)

    with open(backup_sh, "r", encoding="utf-8") as f:
        backup_content = f.read()
    with open(rollback_sh, "r", encoding="utf-8") as f:
        rollback_content = f.read()

    # Safe bash flags
    assert "set -euo pipefail" in backup_content
    assert "set -euo pipefail" in rollback_content
    # AES-256 encryption in backup
    assert "aes-256-cbc" in backup_content
    # Smoke test trigger in rollback
    assert "smoke_test.py" in rollback_content
