import sys
from pathlib import Path
from unittest.mock import patch
import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from core.config import settings
from core.security import decode_token

repo_root = Path(__file__).resolve().parent.parent.parent
if str(repo_root) not in sys.path:
    sys.path.insert(0, str(repo_root))

from scripts.scan_secrets import scan_content  # noqa: E402


def generate_test_rsa_keypair():
    priv = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    priv_pem = priv.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption()
    ).decode("utf-8")
    pub_pem = priv.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo
    ).decode("utf-8")
    return priv_pem, pub_pem


def test_dual_key_jwt_rotation_verifies_old_token():
    # 1. Generate Key A and Key B
    priv_a, pub_a = generate_test_rsa_keypair()
    priv_b, pub_b = generate_test_rsa_keypair()

    # 2. Sign a token with Key A
    token_a = jwt.encode({"sub": "user_123", "exp": 9999999999, "type": "access"}, priv_a, algorithm="RS256")

    # 3. Configure system where Key B is primary, but Key A is previous key
    from core.security import _load_keypair
    _load_keypair.cache_clear()
    with patch.object(settings, "JWT_PRIVATE_KEY", priv_b), \
         patch.object(settings, "JWT_PUBLIC_KEY", pub_b), \
         patch.object(settings, "JWT_PREVIOUS_PUBLIC_KEY", pub_a):

        # Token A must decode successfully via dual-key fallback
        payload = decode_token(token_a)
        assert payload["sub"] == "user_123"

    # 4. If Key A is NOT in previous keys, verification fails with JWTError
    _load_keypair.cache_clear()
    with patch.object(settings, "JWT_PRIVATE_KEY", priv_b), \
         patch.object(settings, "JWT_PUBLIC_KEY", pub_b), \
         patch.object(settings, "JWT_PREVIOUS_PUBLIC_KEY", None):

        with pytest.raises(Exception):
            decode_token(token_a)
    _load_keypair.cache_clear()


def test_secret_scanner_detects_credentials():
    aws_sample = "AKIA" + "IOSFODNN7EXAMPLE"
    gh_sample = "ghp_" + "1234567890abcdefghijklmnopqrstuvwx"
    dirty_text = f"""
    # Sample config file
    aws_key = "{aws_sample}"
    github_token = "{gh_sample}"
    """
    findings = scan_content(dirty_text, "test_config.py")
    assert len(findings) >= 2
    types = [f[0] for f in findings]
    assert "AWS Access Key ID" in types
    assert "GitHub Personal Access Token" in types


def test_secret_scanner_passes_on_clean_code():
    clean_text = """
    import os
    DATABASE_URL = os.getenv("DATABASE_URL")
    def connect():
        return True
    """
    findings = scan_content(clean_text, "clean_service.py")
    assert len(findings) == 0


def test_production_boot_rejects_missing_keys():
    test_settings = settings.model_copy()
    test_settings.ENVIRONMENT = "production"
    test_settings.SECRET_KEY = "test_default_secret_key_which_is_too_short"
    test_settings.JWT_PRIVATE_KEY = None
    test_settings.JWT_PUBLIC_KEY = None
    test_settings.PRIVATE_KEY_PATH = "non_existent_priv.pem"
    test_settings.PUBLIC_KEY_PATH = "non_existent_pub.pem"

    with pytest.raises(RuntimeError):
        test_settings.validate_production_settings()
