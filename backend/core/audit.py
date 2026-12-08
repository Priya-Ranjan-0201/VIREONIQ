"""
VIREONIQ Structured Security Audit Logger
Standardized, tamper-evident audit logging with automated PII scrubbing.
Emits structured JSON events to standard log streams and SIEM collectors.
"""
from datetime import datetime, timezone
from typing import Dict, Any, Optional
import structlog

from core.pii_redactor import PIIRedactor

audit_logger = structlog.get_logger("vireoniq.security_audit")
_pii_redactor = PIIRedactor()

SENSITIVE_KEY_MARKERS = {
    "password", "token", "access_token", "refresh_token", "secret",
    "secret_key", "authorization", "cookie", "private_key", "ssn", "aadhaar"
}


def scrub_metadata(meta: Dict[str, Any]) -> Dict[str, Any]:
    """Recursively scrub passwords, tokens, and PII from audit metadata dicts."""
    sanitized: Dict[str, Any] = {}
    for k, v in meta.items():
        key_lower = str(k).lower()
        if any(marker in key_lower for marker in SENSITIVE_KEY_MARKERS):
            sanitized[k] = "[REDACTED_CREDENTIAL]"
        elif isinstance(v, str):
            sanitized[k] = _pii_redactor.redact(v)
        elif isinstance(v, dict):
            sanitized[k] = scrub_metadata(v)
        elif isinstance(v, list):
            sanitized[k] = [
                _pii_redactor.redact(item) if isinstance(item, str) else item
                for item in v
            ]
        else:
            sanitized[k] = v
    return sanitized


def log_security_event(
    action: str,
    outcome: str,
    actor_id: Optional[str] = None,
    actor_role: str = "anonymous",
    ip: str = "unknown",
    user_agent: Optional[str] = None,
    resource_type: Optional[str] = None,
    resource_id: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Emits a structured JSON security audit record.
    Returns the emitted event dictionary for verification and testing.
    """
    clean_meta = scrub_metadata(metadata or {})
    event_payload = {
        "event_type": "SECURITY_AUDIT",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "action": action,
        "outcome": outcome.upper(),
        "actor": {
            "id": actor_id or "anonymous",
            "role": actor_role,
            "ip": ip,
            "user_agent": user_agent or "unknown",
        },
        "resource": {
            "type": resource_type or "system",
            "id": resource_id or "none",
        },
        "metadata": clean_meta,
    }

    # Emit to structured structlog stream
    audit_logger.info(
        "security_audit_event",
        action=action,
        outcome=outcome.upper(),
        actor_id=actor_id or "anonymous",
        ip=ip,
        resource_type=resource_type or "system",
        **clean_meta
    )

    return event_payload
