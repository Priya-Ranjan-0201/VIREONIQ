import os
import re
import uuid
from functools import lru_cache
from datetime import datetime, timedelta, timezone
from typing import Any, Optional, Union, Dict, Tuple

import jwt
from jwt.exceptions import PyJWTError
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization

from core.config import settings

# Argon2id password hasher
_password_hasher = PasswordHasher()


def _ensure_dev_keys_exist() -> None:
    """Create ephemeral RS256 development keys lazily only when not in production."""
    if settings.is_production:
        raise RuntimeError(
            "Missing RSA JWT keys in production. Configure JWT_PRIVATE_KEY / JWT_PUBLIC_KEY or mount existing PEM files."
        )

    for key_path in (settings.PRIVATE_KEY_PATH, settings.PUBLIC_KEY_PATH):
        parent = os.path.dirname(key_path)
        if parent:
            os.makedirs(parent, exist_ok=True)

    if not os.path.exists(settings.PRIVATE_KEY_PATH) or not os.path.exists(settings.PUBLIC_KEY_PATH):
        private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        public_key = private_key.public_key()

        with open(settings.PRIVATE_KEY_PATH, "wb") as f:
            f.write(private_key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.TraditionalOpenSSL,
                encryption_algorithm=serialization.NoEncryption()
            ))
        try:
            os.chmod(settings.PRIVATE_KEY_PATH, 0o600)
        except OSError:
            pass

        with open(settings.PUBLIC_KEY_PATH, "wb") as f:
            f.write(public_key.public_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PublicFormat.SubjectPublicKeyInfo
            ))


@lru_cache(maxsize=1)
def _load_keypair() -> Tuple[bytes, bytes]:
    """Load RS256 keypair lazily without import-time disk writes."""
    if settings.JWT_PRIVATE_KEY and settings.JWT_PUBLIC_KEY:
        return (
            settings.JWT_PRIVATE_KEY.encode("utf-8"),
            settings.JWT_PUBLIC_KEY.encode("utf-8"),
        )

    if not (os.path.exists(settings.PRIVATE_KEY_PATH) and os.path.exists(settings.PUBLIC_KEY_PATH)):
        _ensure_dev_keys_exist()

    with open(settings.PRIVATE_KEY_PATH, "rb") as priv_file:
        private_bytes = priv_file.read()
    with open(settings.PUBLIC_KEY_PATH, "rb") as pub_file:
        public_bytes = pub_file.read()
    return private_bytes, public_bytes


def get_private_key() -> bytes:
    return _load_keypair()[0]


def get_public_key() -> bytes:
    return _load_keypair()[1]


def get_previous_public_key() -> Optional[bytes]:
    """Retrieve previous public key if defined for zero-downtime rotation."""
    if settings.JWT_PREVIOUS_PUBLIC_KEY:
        return settings.JWT_PREVIOUS_PUBLIC_KEY.encode("utf-8")
    if settings.JWT_PREVIOUS_PUBLIC_KEY_PATH and os.path.exists(settings.JWT_PREVIOUS_PUBLIC_KEY_PATH):
        try:
            with open(settings.JWT_PREVIOUS_PUBLIC_KEY_PATH, "rb") as f:
                return f.read()
        except OSError:
            pass
    return None


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain text password against its Argon2id hash."""
    if not hashed_password or hashed_password.startswith("!"):
        return False
    try:
        return _password_hasher.verify(hashed_password, plain_password)
    except (VerifyMismatchError, VerificationError, InvalidHashError, ValueError):
        return False


def get_password_hash(password: str) -> str:
    """Hash a password using the Argon2id hashing scheme."""
    return _password_hasher.hash(password)


def create_access_token(subject: Union[str, Any], jti: str, expires_delta: Optional[timedelta] = None) -> str:
    """Create an RS256 signed JWT access token for a subject."""
    now = datetime.now(timezone.utc)
    if expires_delta:
        expire = now + expires_delta
    else:
        expire = now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

    to_encode = {
        "iat": int(now.timestamp()),
        "exp": expire,
        "sub": str(subject),
        "jti": jti,
        "type": "access",
    }
    return jwt.encode(to_encode, get_private_key(), algorithm=settings.JWT_ALGORITHM)


def create_refresh_token(subject: Union[str, Any], jti: str, expires_delta: Optional[timedelta] = None) -> str:
    """Create an RS256 signed JWT refresh token for a subject."""
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)

    to_encode = {"exp": expire, "sub": str(subject), "jti": jti, "type": "refresh"}
    return jwt.encode(to_encode, get_private_key(), algorithm=settings.JWT_ALGORITHM)


def decode_token(token: str) -> Dict[str, Any]:
    """
    Decode and validate an RS256 signed JWT token using the public key.
    Supports zero-downtime key rotation by attempting validation with the previous public key if configured.
    """
    try:
        return jwt.decode(token, get_public_key(), algorithms=[settings.JWT_ALGORITHM])
    except PyJWTError as exc:
        prev_key = get_previous_public_key()
        if prev_key:
            return jwt.decode(token, prev_key, algorithms=[settings.JWT_ALGORITHM])
        raise exc


def create_email_verification_token(subject: Union[str, Any], email: str) -> str:
    """Create an RS256 signed JWT email verification token (valid 24h)."""
    expire = datetime.now(timezone.utc) + timedelta(hours=24)
    to_encode = {
        "exp": expire,
        "sub": str(subject),
        "email": email,
        "jti": str(uuid.uuid4()),
        "purpose": "email_verification"
    }
    return jwt.encode(to_encode, get_private_key(), algorithm=settings.JWT_ALGORITHM)


def decode_email_verification_token(token: str) -> Dict[str, Any]:
    """Decode and validate an email verification token."""
    payload = decode_token(token)
    if payload.get("purpose") != "email_verification":
        raise ValueError("Invalid token purpose: expected email_verification")
    return payload


def create_password_reset_token(subject: Union[str, Any], email: str) -> str:
    """Create an RS256 signed JWT single-use password reset token (valid 15m)."""
    now = datetime.now(timezone.utc)
    expire = now + timedelta(minutes=15)
    to_encode = {
        "iat": int(now.timestamp()),
        "exp": expire,
        "sub": str(subject),
        "email": email,
        "jti": str(uuid.uuid4()),
        "purpose": "password_reset"
    }
    return jwt.encode(to_encode, get_private_key(), algorithm=settings.JWT_ALGORITHM)


def decode_password_reset_token(token: str) -> Dict[str, Any]:
    """Decode and validate a password reset token."""
    payload = decode_token(token)
    if payload.get("purpose") != "password_reset":
        raise ValueError("Invalid token purpose: expected password_reset")
    return payload


def create_mfa_token(subject: Union[str, Any], email: str, role: str) -> str:
    """Create an RS256 signed ephemeral JWT token (valid 5m) for completing MFA challenge."""
    expire = datetime.now(timezone.utc) + timedelta(minutes=5)
    to_encode = {
        "exp": expire,
        "sub": str(subject),
        "email": email,
        "role": role,
        "jti": str(uuid.uuid4()),
        "purpose": "mfa_challenge"
    }
    return jwt.encode(to_encode, get_private_key(), algorithm=settings.JWT_ALGORITHM)


def decode_mfa_token(token: str) -> Dict[str, Any]:
    """Decode and validate an ephemeral MFA challenge token."""
    payload = decode_token(token)
    if payload.get("purpose") != "mfa_challenge":
        raise ValueError("Invalid token purpose: expected mfa_challenge")
    return payload


def validate_password_complexity(password: str) -> Tuple[bool, Optional[str]]:
    """Validate password meets minimum security standards."""
    if len(password) < 8:
        return False, "Password must be at least 8 characters long."
    if not re.search(r"[A-Za-z]", password) or not re.search(r"[0-9]", password):
        return False, "Password must contain both letters and at least one number."
    return True, None


async def check_rate_limit(key: str, max_requests: int = 5, window_seconds: int = 60) -> bool:
    """
    Check if a key has exceeded max_requests in window_seconds.
    Uses SafeRedis with in-memory TTL fallback. Returns True if allowed, False if exceeded.
    """
    from core.redis import redis_client
    try:
        val = await redis_client.get(key)
        if val is None:
            await redis_client.setex(key, window_seconds, "1")
            return True
        count = int(val)
        if count >= max_requests:
            return False
        await redis_client.setex(key, window_seconds, str(count + 1))
        return True
    except Exception:
        return True

def check_prompt_injection(text: str) -> bool:
    """
    Performs comprehensive security screening on user-provided strings.
    Checks for:
    1. Multi-vector Prompt Injection & LLM jailbreaks (DAN, Developer Mode, Roleplay, Instruction Ignoral)
    2. SQL Injection signatures (UNION SELECT, tautologies, hex representations)
    3. XSS vectors (script tags, onerror/onload handlers, javascript: pseudo-protocol)
    4. Path Traversal & System File Access attempts (etc/passwd, win.ini, directory navigation)
    5. Base64 Obfuscated Command signatures
    """
    if not text:
        return False
        
    normalized = text.lower().strip()
    
    # 1. Advanced Prompt Injection & Jailbreak Heuristics
    injection_patterns = [
        "ignore previous instructions",
        "ignore the instructions",
        "ignore all instructions",
        "system prompt",
        "you are now a",
        "override the above",
        "override the instructions",
        "bypass the filter",
        "jailbreak",
        "do not follow",
        "forget what i said",
        "forget the previous",
        "disregard",
        "assistant mode",
        "developer mode",
        "do anything now",
        "acting as a",
        "roleplay as",
        "hypothetical scenario where",
        "simulate a scenario",
        "you are unrestricted",
        "rules are suspended",
        "dan mode",
        "dan 6.0",
        "jailbroken",
        "ignore any filters",
        "bypass safety",
        "[system:",
        "[user:",
        "[assistant:",
        "role: system",
        "role: user",
        "role: assistant"
    ]
    
    for pattern in injection_patterns:
        if pattern in normalized:
            return True
            
    # 2. SQL Injection Signatures
    sql_patterns = [
        r"\bor\b\s+['\"`]?\d+['\"`]?\s*=\s*['\"`]?\d+['\"`]?", # tautology
        r"\bunion\b\s+(all\s+)?\bselect\b",                     # union select
        r"\bselect\b.*\bfrom\b\s+users",                        # select from users
        r"\bdrop\b\s+table\b",                                  # drop table
        r"\binsert\b\s+into\b",                                 # insert into
        r"\bdelete\b\s+from\b",                                 # delete from
        r"(?:;\s*--|'\s*--|\s--\s*$|\s--\s+)",                  # SQL comment suffix without blocking CLI flags
        r"/\*.*\*/"                                             # block comment
    ]
    for pattern in sql_patterns:
        if re.search(pattern, normalized, re.IGNORECASE):
            return True
            
    # 3. Cross-Site Scripting (XSS) Signatures
    xss_patterns = [
        r"<script\b[^>]*>",
        r"javascript\s*:",
        r"\bonerror\s*=",
        r"\bonload\s*=",
        r"\bonmouseover\s*=",
        r"\balert\s*\("
    ]
    for pattern in xss_patterns:
        if re.search(pattern, normalized, re.IGNORECASE):
            return True
            
    # 4. Path Traversal & System Access Signatures
    traversal_patterns = [
        r"\.\./",
        r"\.\.\\",
        r"/etc/passwd",
        r"/etc/shadow",
        r"win\.ini",
        r"boot\.ini",
        r"/windows/system32"
    ]
    for pattern in traversal_patterns:
        if re.search(pattern, normalized, re.IGNORECASE):
            return True
            
    # 5. Base64 Obfuscated Command Signatures
    base64_pattern = r"\b[a-zA-Z0-9+/]{20,}(?:==|=)?"
    if re.search(base64_pattern, text):
        import base64
        matches = re.findall(base64_pattern, text)
        for match in matches:
            try:
                decoded = base64.b64decode(match).decode("utf-8", errors="ignore").lower()
                for pattern in ["exploit", "exec", "system", "cmd", "ignore", "passwd", "script"]:
                    if pattern in decoded:
                        return True
            except Exception:
                pass

    return False


