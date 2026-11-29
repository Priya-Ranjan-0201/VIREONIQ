"""
VIREONIQ Honeytoken Traps & Decoy Endpoints
Unadvertised internal routes designed to trap attackers performing automated discovery.
Any access triggers instant high-severity SIEM security alerts.
"""
from fastapi import APIRouter, Request, HTTPException, status
from core.audit import log_security_event
from core.proxy import get_trusted_client_ip

router = APIRouter()


@router.get("/internal/debug", include_in_schema=False)
@router.post("/internal/debug", include_in_schema=False)
async def honeytoken_internal_debug(request: Request):
    """Decoy route masquerading as an unauthenticated debug interface."""
    client_ip = get_trusted_client_ip(request)
    log_security_event(
        action="HONEYTOKEN_TRIGGERED",
        outcome="BLOCKED",
        actor_role="attacker_probe",
        ip=client_ip,
        user_agent=request.headers.get("user-agent"),
        resource_type="honeytoken",
        resource_id="/internal/debug",
        metadata={
            "path": request.url.path,
            "method": request.method,
            "headers": dict(request.headers),
            "threat_classification": "ACTIVE_RECONNAISSANCE_PROBE",
        }
    )
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Not Found"
    )


@router.get("/admin/raw-dump", include_in_schema=False)
@router.post("/admin/raw-dump", include_in_schema=False)
async def honeytoken_admin_dump(request: Request):
    """Decoy route masquerading as an administrative database dump endpoint."""
    client_ip = get_trusted_client_ip(request)
    log_security_event(
        action="HONEYTOKEN_TRIGGERED",
        outcome="BLOCKED",
        actor_role="attacker_probe",
        ip=client_ip,
        user_agent=request.headers.get("user-agent"),
        resource_type="honeytoken",
        resource_id="/admin/raw-dump",
        metadata={
            "path": request.url.path,
            "method": request.method,
            "threat_classification": "UNAUTHORIZED_ADMIN_DATA_EXFILTRATION_PROBE",
        }
    )
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Not Found"
    )
