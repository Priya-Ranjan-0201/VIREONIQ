# VIREONIQ: Detection, Alerting & Security Playbooks
*Phase S11 SIEM Alert Triage & Incident Handling Runbooks*

---

## Playbook 1: Brute Force & Credential Stuffing
- **Trigger:** > 10 failed login attempts (`AUTH_LOGIN_FAILED`) against a single user account or from a single IP within 5 minutes, or burst of SlowAPI 429 errors on `/api/v1/auth/login`.
- **Automated Response:**
  1. SlowAPI rate limiter returns HTTP 429 (`Retry-After: 60s`).
  2. If sustained, IP is added to temporary Redis blocking set (`ip_blocked:{ip}`) for 15 minutes.
- **Analyst Investigation Steps:**
  1. Query SIEM for `action: "AUTH_LOGIN_FAILED"` grouped by `actor.ip` and `metadata.email`.
  2. Check whether target user accounts have MFA enabled.
  3. If user account password was successfully guessed on subsequent attempt, trigger session invalidation:
     `SET user_session_revoked_before:{user_id} <now>`
  4. Send security notification email to affected user.

---

## Playbook 2: Honeytoken Trigger Investigation
- **Trigger:** Any HTTP request hitting `/api/v1/internal/debug` or `/api/v1/admin/raw-dump`.
- **Severity:** **HIGH / P1**.
- **Automated Response:**
  1. Emits `HONEYTOKEN_TRIGGERED` audit event.
  2. Returns immediate HTTP 404 (revealing no reconnaissance signal to attacker).
- **Analyst Investigation Steps:**
  1. Identify calling IP and User-Agent from audit log.
  2. Correlate IP against all application logs over the previous 24 hours to find other probed paths.
  3. If IP belongs to a residential proxy or VPN, block IP at Cloudflare WAF / ingress reverse proxy.
  4. Inspect whether any authenticated session was attached to the honeytoken request. If so, suspend user account pending review.

---

## Playbook 3: Abnormal LLM Spend Rate / Denial-of-Wallet
- **Trigger:** Global provider cost spike > $50/hour, or single user consuming > 50,000 tokens within 10 minutes.
- **Automated Response:**
  1. Rate limiter trips per-user quota.
  2. If global threshold exceeded, provider circuit breaker trips.
- **Analyst Investigation Steps:**
  1. Check `orchestrator.py` metrics for top consuming `actor_id` and endpoint.
  2. If single user abusing free tier, suspend user and set quota to 0.
  3. If upstream provider compromised or billing anomaly, trip provider kill switch:
     `set_provider_status("deepseek", enabled=False)`
  4. Re-route critical workflows to fallback models (e.g. Gemini / Claude).

---

## Playbook 4: Code Sandbox Starvation / Fork Bomb Alarm
- **Trigger:** > 5 consecutive job timeouts (`status_id: 5`) or runner process cap alarms (`status_id: 13`).
- **Automated Response:**
  1. Judge0 process cap terminates tasks exceeding 64 PIDs.
  2. Runner restarts with clean `tmpfs` sandbox.
- **Analyst Investigation Steps:**
  1. Retrieve offending submission token from `code_execution_service` log.
  2. Review submitted code AST for infinite loops (`while True: os.fork()`) or memory leaks.
  3. If malicious intent detected, permanently ban user account.

---

## Playbook 5: SSRF / Cloud Metadata Probe Alarm
- **Trigger:** Webhook or URL analyzer endpoint records `validate_url_against_ssrf` rejection with `BLOCKED_PRIVATE_IP` or `BLOCKED_METADATA_IP`.
- **Severity:** **HIGH / P1**.
- **Automated Response:** Returns HTTP 400 with SSRF block description.
- **Analyst Investigation Steps:**
  1. Determine target URL submitted (e.g. `169.254.169.254` or internal hostname).
  2. Verify that no outbound connections escaped to the internal network.
  3. Suspend user submitting SSRF payload.

---
*Student research project. Not an official government system. Not safety-certified.*
