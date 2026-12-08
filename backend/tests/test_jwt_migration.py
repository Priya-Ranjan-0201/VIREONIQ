"""Tests for PyJWT RS256 enforcement, key rotation, and argon2-cffi password hashing."""

from datetime import datetime, timedelta, timezone
import jwt
from jwt.exceptions import PyJWTError
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization
import pytest

from core import security
from core.security import (
    create_access_token,
    decode_token,
    get_password_hash,
    verify_password,
)


def _generate_rsa_keypair() -> tuple[str, str]:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    priv_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode("utf-8")
    pub_pem = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("utf-8")
    return priv_pem, pub_pem


def test_jwt_alg_none_rejected() -> None:
    """Tokens with alg=none must be rejected."""
    forged = jwt.encode(
        {
            "sub": "attacker",
            "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
            "type": "access",
        },
        key=None,
        algorithm="none",
    )
    with pytest.raises(PyJWTError):
        decode_token(forged)


def test_jwt_wrong_key_rejected() -> None:
    """Tokens signed with an unrecognized RSA private key must be rejected."""
    rogue_priv, _ = _generate_rsa_keypair()
    token = jwt.encode(
        {
            "sub": "attacker",
            "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
            "type": "access",
        },
        rogue_priv,
        algorithm="RS256",
    )
    with pytest.raises(PyJWTError):
        decode_token(token)


def test_jwt_expired_rejected() -> None:
    """Expired access tokens must be rejected."""
    expired = create_access_token(
        subject="user-1",
        jti="jti-expired",
        expires_delta=timedelta(minutes=-5),
    )
    with pytest.raises(PyJWTError):
        decode_token(expired)


def test_jwt_dual_key_rotation(monkeypatch: pytest.MonkeyPatch) -> None:
    """Tokens signed by the previous key must decode when JWT_PREVIOUS_PUBLIC_KEY is set."""
    prev_priv, prev_pub = _generate_rsa_keypair()
    old_token = jwt.encode(
        {
            "sub": "rotated-user",
            "jti": "jti-rotated",
            "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
            "type": "access",
        },
        prev_priv,
        algorithm="RS256",
    )
    monkeypatch.setattr(security, "get_previous_public_key", lambda: prev_pub)
    payload = decode_token(old_token)
    assert payload["sub"] == "rotated-user"


def test_argon2_hash_and_verify() -> None:
    """Argon2id hashing and verification via argon2-cffi."""
    hashed = get_password_hash("StrongPass!2026")
    assert hashed.startswith("$argon2id$")
    assert verify_password("StrongPass!2026", hashed) is True
    assert verify_password("WrongPass!2026", hashed) is False
    assert verify_password("anything", "!unusable-account") is False
    assert verify_password("anything", "not-a-valid-hash") is False
