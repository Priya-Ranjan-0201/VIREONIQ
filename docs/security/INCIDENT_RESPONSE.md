# VIREONIQ: Security Incident Response Plan & Breach Protocol
*Phase S11 Comprehensive Incident Handling & Regulatory Compliance*

---

## 1. Incident Severity Classifications

| Severity | Definition | Examples | SLA to Acknowledge | SLA to Contain |
| :--- | :--- | :--- | :--- | :--- |
| **P0 — Critical** | Active, verified compromise of production database, cryptographic signing keys, or mass candidate PII exfiltration. | SQL injection exfiltration, RSA JWT private key leak, ransomware on storage. | **< 15 minutes** | **< 1 hour** |
| **P1 — High** | Severe security control failure or active adversary probe with potential for privilege escalation. | Honeytoken triggered, SSRF targeting AWS metadata, unauthorized admin role assignment. | **< 30 minutes** | **< 4 hours** |
| **P2 — Medium** | Limited security degradation without confirmed data loss or system compromise. | Sustained credential stuffing brute force, intermittent rate limiter degradation. | **< 2 hours** | **< 24 hours** |
| **P3 — Low** | Minor security anomaly or non-exploitable defect. | Unpinned action warning, non-sensitive error log anomaly. | **< 24 hours** | **< 72 hours** |

---

## 2. Five-Phase Incident Response Lifecycle

```
[Phase 1: Detection & Triage]
       │
       ▼
[Phase 2: Containment (Isolate & Revoke)]
       │
       ▼
[Phase 3: Eradication (Patch & Purge)]
       │
       ▼
[Phase 4: Recovery (Verify & Restore)]
       │
       ▼
[Phase 5: Post-Mortem & Regulatory Disclosure]
```

### Phase 1: Detection & Triage
- Collect alert payload from SIEM / `structlog` stream.
- Form Incident Response Team: Lead Engineer (Incident Commander), Security Officer, Legal Counsel.
- Establish out-of-band communication channel (Signal / secure war room).

### Phase 2: Containment
- **Credential Revocation:** If credentials compromised, immediately trigger rotation runbooks in `docs/security/SECRETS.md`.
- **Global Session Invalidation:** Invalidate all active tokens for compromised users:
  `SET user_session_revoked_before:{user_id} <now>`
- **Network Isolation:** Block malicious IP subnets at Cloudflare WAF / NGINX reverse proxy.
- **Provider Kill Switch:** If LLM or sandbox abused, flip runtime kill switch (`set_provider_status`, `ENABLE_SERVER_CODE_EXECUTION=False`).

### Phase 3: Eradication
- Identify root cause vector (e.g. unpatched dependency, injection bug, or misconfigured route).
- Develop patch on `secure/hotfix-*` branch with regression test.
- Verify fix in isolated ephemeral staging runner.
- Merge and deploy fix.

### Phase 4: Recovery
- Restore data from verified, encrypted offline backup if data was damaged.
- Run database consistency and integrity verification scripts.
- Gradually lift degraded-mode rate limits while monitoring SIEM dashboards for re-infection attempts.

### Phase 5: Post-Mortem & Regulatory Notifications
- Complete root cause analysis within 5 business days.
- **Statutory Notification Timelines:**
  - **India CERT-In / DPDP Act 2023:** Mandatory reporting of cyber incidents within **6 hours** of notice.
  - **EU GDPR (Article 33):** Mandatory supervisory authority notification within **72 hours** if candidate personal data was impacted.

---

## 3. Incident Tabletop Drill Notes (Simulated Credential Leak)

**Drill Scenario:** A test repository commit inadvertently exposed an AWS S3 access key secret.
- **Drill Date:** November 2026
- **Participants:** Security Lead & Backend Maintainer
- **Exercise Execution:**
  1. Triggered `scripts/scan_secrets.py` on simulated diff -> Alert generated in 0.12s.
  2. Executed AWS IAM key rotation protocol -> Created secondary key, updated staging env, deactivated compromised key in 3 minutes 40 seconds.
  3. Checked AWS CloudTrail logs for unauthorized S3 `GetObject` calls -> Confirmed zero unauthorized reads occurred during the exposure window.
  4. Updated `docs/security/ROTATION.md` with incident details and resolution status.
- **Drill Outcome:** **SUCCESSFUL**. Recovery completed in under 5 minutes with zero service interruption.

---
*Student research project. Not an official government system. Not safety-certified.*
