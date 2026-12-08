"""
RFC 6238 Compliant TOTP (Time-Based One-Time Password) & Backup Code Engine
Pure standard library implementation (hmac, hashlib, time, base64, secrets).
"""
import base64
import hashlib
import hmac
import secrets
import struct
import time
from typing import List, Tuple, Optional
from core.security import get_password_hash, verify_password


def generate_totp_secret() -> str:
    """Generate a high-entropy 20-byte base32-encoded secret for TOTP."""
    raw_secret = secrets.token_bytes(20)
    return base64.b32encode(raw_secret).decode("ascii")


def get_totp_token(secret: str, interval: int = 30, for_time: Optional[float] = None) -> str:
    """
    Generate a 6-digit TOTP token for the given base32 secret according to RFC 6238.
    """
    if for_time is None:
        for_time = time.time()
    
    # Standard 30-second time step
    time_step = int(for_time // interval)
    
    # Pad base32 secret if needed
    cleaned_secret = secret.strip().replace(" ", "").upper()
    pad_len = (8 - len(cleaned_secret) % 8) % 8
    cleaned_secret += "=" * pad_len
    key = base64.b32decode(cleaned_secret)
    
    # Pack counter as 8-byte big-endian integer
    msg = struct.pack(">Q", time_step)
    
    # HMAC-SHA1 as per RFC 6238 default
    digest = hmac.new(key, msg, hashlib.sha1).digest()
    
    # Dynamic truncation
    offset = digest[-1] & 0x0F
    code_bytes = digest[offset:offset + 4]
    code_int = struct.unpack(">I", code_bytes)[0] & 0x7FFFFFFF
    
    # 6-digit code
    code = code_int % 1000000
    return f"{code:06d}"


def verify_totp_token(secret: str, token: str, window: int = 1, interval: int = 30) -> bool:
    """
    Verify a 6-digit TOTP token against secret, allowing for clock skew of +/- window intervals.
    """
    if not token or len(token.strip()) != 6 or not token.strip().isdigit():
        return False
    
    token = token.strip()
    now = time.time()
    
    for offset in range(-window, window + 1):
        check_time = now + (offset * interval)
        if get_totp_token(secret, interval=interval, for_time=check_time) == token:
            return True
            
    return False


def get_provisioning_uri(secret: str, account_name: str, issuer_name: str = "VIREONIQ") -> str:
    """
    Generate the otpauth:// URI for QR code generation in authenticator apps.
    """
    import urllib.parse
    account_encoded = urllib.parse.quote(account_name)
    issuer_encoded = urllib.parse.quote(issuer_name)
    return (
        f"otpauth://totp/{issuer_encoded}:{account_encoded}"
        f"?secret={secret}&issuer={issuer_encoded}&algorithm=SHA1&digits=6&period=30"
    )


def generate_backup_codes(count: int = 8) -> Tuple[List[str], List[str]]:
    """
    Generate random one-time backup codes and their Argon2id hashes.
    Returns: (plain_codes, hashed_codes)
    """
    plain_codes = []
    hashed_codes = []
    
    for _ in range(count):
        # 10-char alphanumeric code: XXXX-XXXX
        part1 = secrets.token_hex(2).upper()
        part2 = secrets.token_hex(2).upper()
        code = f"{part1}-{part2}"
        plain_codes.append(code)
        hashed_codes.append(get_password_hash(code))
        
    return plain_codes, hashed_codes


def verify_and_burn_backup_code(plain_code: str, hashed_codes: List[str]) -> Tuple[bool, List[str]]:
    """
    Verify if plain_code matches any hashed backup code.
    If matched, burns the used code and returns (True, remaining_hashed_codes).
    """
    plain_code_clean = plain_code.strip().upper()
    
    for idx, hcode in enumerate(hashed_codes):
        if verify_password(plain_code_clean, hcode):
            remaining = [c for i, c in enumerate(hashed_codes) if i != idx]
            return True, remaining
            
    return False, hashed_codes
