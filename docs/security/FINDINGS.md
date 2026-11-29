# VIREONIQ Security Findings Register (Phase S0)

> **Standard:** OWASP Top 10, OWASP API Security Top 10, ASVS Level 2  
> **Status:** Baseline Established (Phase S0)  
> **Total Active Findings:** 20 Findings (1 Critical, 8 High, 8 Medium, 3 Low)  
> **Remediation Policy:** No unilateral code modifications in S0. Every finding is documented with exploit scenario, technical root cause, planned remediation phase, and target regression test.

---

## 1. Summary of Findings by Severity

| Finding ID | Severity | Category | Title | Target Phase | Status |
|:--|:---:|:---|:---|:---:|:---:|
| `SEC-001` | **CRITICAL** | Rate Limiting | Rate limiting not applied to any backend endpoint | Phase S2 | **OPEN** |
| `SEC-002` | **HIGH** | Network / Proxy | Client-IP spoofing and unverified proxy header trust | Phase S2 | **OPEN** |
| `SEC-003` | **HIGH** | Session / Auth | Access token stored in browser `localStorage` (XSS hazard) | Phase S2 | **OPEN** |
| `SEC-004` | **HIGH** | Architecture | Silent fallbacks to in-memory mocks (`SafeRedis`, `MockQdrantClient`) | Phase S2 | **OPEN** |
| `SEC-005` | **HIGH** | Data Storage | Uploaded resumes stored on local ephemeral container filesystem | Phase S2 | **OPEN** |
| `SEC-006` | **HIGH** | Input / DoS | Inconsistent upload validation and unbuffered 5MB memory loading | Phase S2 | **OPEN** |
| `SEC-007` | **HIGH** | Supply Chain | Unpatched dependency advisories (`python-jose`, `jspdf`, `passlib`) | Phase S2 | **OPEN** |
| `SEC-008` | **HIGH** | Sandbox / RCE | Code execution sandbox lack of egress controls and compose isolation | Phase S6 | **OPEN** |
| `SEC-009` | **HIGH** | AI / LLM | PII redactor disconnected from external LLM provider call paths | Phase S5 | **OPEN** |
| `SEC-010` | **MEDIUM** | Credentials | Default credentials and seed passwords in Git history | Phase S2 / S9 | **OPEN** |
| `SEC-011` | **MEDIUM** | Auth / Logs | WebSocket JWT accepted via query parameter (log leakage) | Phase S2 | **OPEN** |
| `SEC-012` | **MEDIUM** | Browser Security | Missing Content Security Policy and HTTP security headers on SPA host | Phase S7 | **OPEN** |
| `SEC-013` | **MEDIUM** | Network / CORS | Development localhost origins in default CORS configuration | Phase S8 | **OPEN** |
| `SEC-014` | **MEDIUM** | Attack Surface | Idle Celery worker and beat schedules without active task dispatches | Phase S8 | **OPEN** |
| `SEC-015` | **MEDIUM** | Frontend Build | Mock authentication code path shipped in frontend build tree | Phase S7 | **OPEN** |
| `SEC-016` | **MEDIUM** | Cryptography | Credential issuance key rotation and public verification endpoint | Phase S2 | **OPEN** |
| `SEC-017` | **MEDIUM** | Database RBAC | Application database connection lacks DDL least-privilege separation | Phase S3 | **OPEN** |
| `SEC-018` | **LOW** | Information Disclosure | OpenAPI documentation exposure in production mode | Phase S8 | **OPEN** |
| `SEC-019` | **LOW** | Detection / SIEM | Absence of honeytoken traps and structured security audit alerts | Phase S11 | **OPEN** |
| `SEC-020` | **LOW** | Email Security | Missing SPF, DKIM, and DMARC enforcement runbook for transactional mail | Phase S8 | **OPEN** |

---

## 2. Detailed Findings Register

### SEC-001: Rate Limiting Not Actually Applied to Any Endpoint
- **Severity:** **CRITICAL**
- **Category:** Rate Limiting / Abuse Prevention
- **Exploit Scenario:** An attacker can perform automated credential stuffing against `/api/v1/auth/login`, generate thousands of fake accounts via `/api/v1/auth/register`, or drain OpenAI/Anthropic/Gemini budgets by flooding LLM-backed endpoints (`/career-simulator`, `/resume/analyze`, `/interview`), incurring direct financial losses within minutes.
- **Root Cause:** `backend/main.py` instantiates `Limiter(key_func=get_remote_address)` and registers `SlowAPIMiddleware`, but zero `@limiter.limit(...)` decorators exist on any router endpoint, and no `default_limits` are configured.
- **Affected Files:** `backend/main.py`, `backend/api/api_v1/router.py`
- **Target Phase:** Phase S2
- **Regression Test:** `tests/test_rate_limiting_real.py` (proves 429 Too Many Requests triggers under high concurrent request volume across multi-worker setups).

---

### SEC-002: Client-IP Identification Insecure Behind Reverse Proxies
- **Severity:** **HIGH**
- **Category:** Network / Proxy Trust
- **Exploit Scenario:** Behind Cloudflare, an nginx ingress, or Docker bridge networks, `get_remote_address` reads the socket peer IP (the reverse proxy's internal IP). Consequently, one abusive client can cause the proxy IP to be rate-limited, creating a Denial of Service for all legitimate users. Alternatively, an attacker sends arbitrary `X-Forwarded-For: <random-ip>` headers to trivially bypass any per-IP throttling.
- **Root Cause:** No trusted proxy allowlist or uvicorn `ProxyHeadersMiddleware` is configured; headers are read without cryptographic or network origin validation.
- **Affected Files:** `backend/main.py`, `backend/core/config.py`
- **Target Phase:** Phase S2
- **Regression Test:** `tests/test_proxy_ip_spoofing.py` (proves spoofed `X-Forwarded-For` from untrusted peers is ignored, while authenticated proxy headers are honored).

---

### SEC-003: Access Token Stored in Browser `localStorage`
- **Severity:** **HIGH**
- **Category:** Session Security / XSS
- **Exploit Scenario:** If any third-party script, dependency vulnerability, or Cross-Site Scripting (XSS) vulnerability is triggered in the SPA, malicious JavaScript can execute `localStorage.getItem('placeiq-auth')` and exfiltrate the user's JWT access token, resulting in complete account takeover without user awareness.
- **Root Cause:** `frontend/src/store/authStore.ts` persists the Bearer token in browser storage, and `backend/api/deps.py` expects an `Authorization: Bearer <token>` header.
- **Affected Files:** `frontend/src/store/authStore.ts`, `backend/api/deps.py`, `backend/main.py`
- **Target Phase:** Phase S2
- **Regression Test:** `frontend/src/__tests__/auth_storage.test.ts` (verifies access tokens are never exposed in `localStorage` or `sessionStorage` and use `HttpOnly; Secure; SameSite=Lax` cookies).

---

### SEC-004: Silent Fallbacks to In-Memory Mocks in Production
- **Severity:** **HIGH**
- **Category:** Architecture / Fail-Closed
- **Exploit Scenario:** If Redis experiences network partitioning or crashes, `SafeRedis` silently falls back to an in-memory dictionary. Revoked JWT tokens, active session counters, and rate-limit states become isolated to a single process. When an attacker connects to another backend replica or restarts occur, revoked credentials and banned IPs become valid again.
- **Root Cause:** `backend/core/redis.py` (`SafeRedis`) and `backend/core/qdrant.py` (`MockQdrantClient`) catch exceptions and silently degrade to ephemeral mock clients rather than failing closed in production.
- **Affected Files:** `backend/core/redis.py`, `backend/core/qdrant.py`
- **Target Phase:** Phase S2
- **Regression Test:** `tests/test_fail_closed_production.py` (proves the application refuses startup or fails with HTTP 503 when critical backing services are unreachable).

---

### SEC-005: Uploaded Resumes Written Directly to Local Container Filesystem
- **Severity:** **HIGH**
- **Category:** Data Protection / Persistence
- **Exploit Scenario:** A container restart or redeployment destroys all uploaded candidate resumes. Furthermore, sensitive personal candidate documents reside unencrypted on the local host drive without automated cleanup when an account is deleted, violating privacy requirements.
- **Root Cause:** `backend/services/resume_service.py` defines `UPLOAD_DIR = "uploads"` without volume persistence in `docker-compose.yml`, encryption-at-rest, or lifecycle hooks.
- **Affected Files:** `backend/services/resume_service.py`, `docker-compose.yml`
- **Target Phase:** Phase S2
- **Regression Test:** `tests/test_resume_storage_lifecycle.py` (verifies upload encryption, signed URL access, and immediate document deletion upon account deletion).

---

### SEC-006: Inconsistent Upload Validation and Memory Buffering DoS
- **Severity:** **HIGH**
- **Category:** Input Validation / DoS
- **Exploit Scenario:** An attacker uploads a 500 MB malformed file to `/api/v1/resume-builder/upload`. The server reads the entire stream into RAM before checking size limits, leading to out-of-memory (OOM) crashes of the backend container. Additionally, relying on client-supplied `Content-Type` permits uploading polyglot or executable payloads.
- **Root Cause:** `resume_builder.py` trusts `file.content_type` rather than magic bytes and reads the entire payload into memory prior to size boundary checks.
- **Affected Files:** `backend/api/api_v1/endpoints/resume_builder.py`, `backend/services/resume_service.py`
- **Target Phase:** Phase S2
- **Regression Test:** `tests/test_upload_streaming_limits.py` (verifies stream rejection at 5MB threshold without RAM buffering, plus strict magic-byte verification).

---

### SEC-007: Supply Chain Dependencies with Unpatched Vulnerabilities
- **Severity:** **HIGH**
- **Category:** Supply Chain Security
- **Exploit Scenario:** Known vulnerabilities in cryptographic libraries (`python-jose` PYSEC-2026-4298 algorithm confusion) and client-side PDF generation (`jspdf` prototype pollution) can be leveraged for signature bypass or client execution.
- **Root Cause:** `python-jose==3.5.0` is unmaintained; `jspdf` is included in frontend `package.json` despite being unused.
- **Affected Files:** `backend/requirements.txt`, `frontend/package.json`
- **Target Phase:** Phase S2
- **Regression Test:** Automated `pip-audit` and `npm audit` gates passing in CI with 0 high/critical vulnerabilities.

---

### SEC-008: Code Execution Sandbox Lacks Host Egress Isolation
- **Severity:** **HIGH**
- **Category:** Remote Code Execution / Abuse
- **Exploit Scenario:** The `/api/v1/code` execution service dispatches untrusted student code to whatever `JUDGE0_API_URL` specifies. If misconfigured or routed locally, malicious code can scan the internal Docker network, exfiltrate environment variables, or perform outbound crypto-mining attacks.
- **Root Cause:** `docker-compose.yml` does not declare a hardened, egress-isolated Judge0 container network with restricted memory and CPU limits.
- **Affected Files:** `backend/services/code_execution_service.py`, `docker-compose.yml`
- **Target Phase:** Phase S6
- **Regression Test:** `tests/test_sandbox_network_isolation.py` (proves outbound network access, filesystem tampering, and fork-bombs are completely blocked).

---

### SEC-009: PII Redactor Disconnected from External LLM Provider Call Paths
- **Severity:** **HIGH**
- **Category:** AI Safety / Privacy Leakage
- **Exploit Scenario:** Resumes containing candidate phone numbers, physical addresses, government IDs, and email addresses are transmitted in plaintext to external LLM API endpoints (OpenAI, Anthropic, Gemini), resulting in unconsented personal data exfiltration.
- **Root Cause:** `core/pii_redactor.py` is only referenced by eval red-team test scripts; none of the 22 operational LLM service wrappers call it before dispatching prompts.
- **Affected Files:** `backend/core/llm/orchestrator.py`, `backend/services/resume_service.py`, `backend/services/gap_engine.py`
- **Target Phase:** Phase S5
- **Regression Test:** `tests/test_llm_pii_redaction_chokepoint.py` (verifies 100% of outbound LLM prompts pass through the redactor and strip direct identifiers).

---

### SEC-010: Default Credentials and Seed Passwords in Git History
- **Severity:** **MEDIUM**
- **Category:** Secrets Management
- **Exploit Scenario:** Historical commit diffs contain references to `admin@example.com` / `password` and `SecurePassword@123!`. If an attacker obtains repository read access, they may attempt credential stuffing against deployed staging or production environments using historical passwords.
- **Root Cause:** Early developmental commits included test credentials in documentation and database seeding scripts.
- **Affected Files:** Git commit history, `docs/security/ROTATION.md`
- **Target Phase:** Phase S2 / Phase S9
- **Regression Test:** Gitleaks CI workflow scan confirming 0 unmanaged secrets.

---

### SEC-011: WebSocket JWT Token Accepted via Query Parameter
- **Severity:** **MEDIUM**
- **Category:** Authentication / Logging
- **Exploit Scenario:** When connecting to real-time interview or simulation WebSockets (`/ws/interview?token=...`), the user's JWT access token is written to intermediate HTTP proxy access logs, Cloudflare logs, and browser history.
- **Root Cause:** `advanced_modes.py` accepts the authentication token as a URL query parameter rather than via the initial HTTP upgrade header or a short-lived, single-use ticket.
- **Affected Files:** `backend/api/api_v1/endpoints/advanced_modes.py`
- **Target Phase:** Phase S2
- **Regression Test:** `tests/test_websocket_ticket_auth.py` (proves token-in-query-string is rejected in favor of one-time ticket authentication).

---

### SEC-012: Missing SPA Security Headers and Strict CSP
- **Severity:** **MEDIUM**
- **Category:** Browser Defense
- **Exploit Scenario:** Without a strict Content Security Policy, an XSS flaw in a dependency or rendering module can freely execute inline scripts, connect to attacker-controlled origins, and iframe the application for clickjacking.
- **Root Cause:** `frontend/nginx.conf` serves static SPA assets without setting CSP, `X-Content-Type-Options`, `Referrer-Policy`, or `Permissions-Policy`.
- **Affected Files:** `frontend/nginx.conf`, `deploy/`
- **Target Phase:** Phase S7
- **Regression Test:** `frontend/src/__tests__/security_headers.test.ts` (verifies exact CSP directives on SPA response headers).

---

### SEC-013: Development Localhost Origins in Default CORS Settings
- **Severity:** **MEDIUM**
- **Category:** Network / CORS
- **Exploit Scenario:** If `BACKEND_CORS_ORIGINS` defaults to permitting `http://localhost:3000` or `http://localhost:5173` in a staging environment, an attacker running a local script on an authenticated victim's machine could execute cross-origin authenticated requests.
- **Root Cause:** `core/config.py` allows default localhost origins when `ENVIRONMENT` is not strictly enforced as `production`.
- **Affected Files:** `backend/core/config.py`, `backend/main.py`
- **Target Phase:** Phase S8
- **Regression Test:** `tests/test_cors_production_validation.py` (verifies non-production origins are rejected in production mode).

---

### SEC-014: Idle Celery Worker & Beat Schedules Without Callers
- **Severity:** **MEDIUM**
- **Category:** Attack Surface Minimization
- **Exploit Scenario:** Running background Celery workers and scheduler daemons that have no active application callers introduces unnecessary container processes, Redis message queues, and memory consumption that could be hijacked if compromised.
- **Root Cause:** Celery task files exist with zero active `.delay()` or `.apply_async()` dispatchers in the codebase.
- **Affected Files:** `backend/workers/celery_app.py`, `docker-compose.yml`
- **Target Phase:** Phase S8
- **Regression Test:** Code audit and task dispatcher verification in `tests/test_celery_dispatchers.py`.

---

### SEC-015: Frontend Mock Authentication Artifacts in Build Tree
- **Severity:** **MEDIUM**
- **Category:** Code Hygiene / Authentication
- **Exploit Scenario:** If the mock authentication provider (`mockAuth.ts`) is accidentally bundled or enabled in production, an attacker could simulate an authenticated session without contacting the backend.
- **Root Cause:** `frontend/src/services/mockAuth.ts` is compiled into the source tree and guarded only by client-side environment flags.
- **Affected Files:** `frontend/src/services/mockAuth.ts`, `frontend/src/pages/LoginPage.tsx`
- **Target Phase:** Phase S7
- **Regression Test:** `frontend/src/__tests__/mock_auth_bundle.test.ts` (proves production build bundle contains zero mock authentication paths).

---

### SEC-016: Asymmetric Credential Signing Scope & Verification
- **Severity:** **MEDIUM**
- **Category:** Cryptographic Verification
- **Exploit Scenario:** Third-party universities or employers cannot verify issued skill credentials independently without access to the server's private secret, or a compromise of a symmetric key allows universal credential forgery.
- **Root Cause:** Historical implementation used symmetric HMAC; Phase L6 implemented RS256, which requires verification against the public JWKS endpoint.
- **Affected Files:** `backend/services/credential_issuance_service.py`, `backend/api/api_v1/endpoints/credentials.py`
- **Target Phase:** Phase S2
- **Regression Test:** `tests/test_asymmetric_credential_verification.py` (proves RS256 verification using the public key endpoint).

---

### SEC-017: Database User Lacks Least-Privilege DDL Separation
- **Severity:** **MEDIUM**
- **Category:** Database Security
- **Exploit Scenario:** If an SQL injection vulnerability were introduced in a dynamic query, the application's database user could execute `DROP TABLE`, `ALTER TABLE`, or create unauthorized database roles.
- **Root Cause:** The application connection string uses the same PostgreSQL role as Alembic migration scripts.
- **Affected Files:** `docker-compose.yml`, `docs/DATABASE.md`
- **Target Phase:** Phase S3
- **Regression Test:** `tests/test_db_least_privilege.py` (verifies application user is restricted to `SELECT, INSERT, UPDATE, DELETE`).

---

### SEC-018: OpenAPI & Swagger Documentation Exposure in Production
- **Severity:** **LOW**
- **Category:** Information Disclosure
- **Exploit Scenario:** Exposing interactive API docs (`/docs`, `/redoc`, `/openapi.json`) in production provides attackers with an exact schema of all internal endpoints, parameters, and error types.
- **Root Cause:** FastAPI enables `/docs` and `/redoc` by default unless explicitly set to `None` when `ENVIRONMENT=production`.
- **Affected Files:** `backend/main.py`
- **Target Phase:** Phase S8
- **Regression Test:** `tests/test_production_docs_disabled.py` (verifies HTTP 404 on `/docs` and `/openapi.json` under production environment).

---

### SEC-019: Missing Honeytoken Traps & Intrusion Detection
- **Severity:** **LOW**
- **Category:** Detection & Incident Response
- **Exploit Scenario:** Attackers scanning the API or probing for administrative panels do not trigger immediate alarms, allowing reconnaissance to proceed undetected.
- **Root Cause:** No decoy endpoints (e.g. `/api/v1/internal/admin-debug`) or canary tokens are wired to alert handlers.
- **Affected Files:** `backend/api/api_v1/endpoints/`, `docs/security/`
- **Target Phase:** Phase S11
- **Regression Test:** `tests/test_honeytoken_alerting.py` (proves any request to canary routes generates a critical audit alert).

---

### SEC-020: Missing Email Domain Security Verification Runbook
- **Severity:** **LOW**
- **Category:** Email Spoofing / Reputation
- **Exploit Scenario:** Phishers send forged password-reset emails impersonating `@vireoniq.com` if SPF, DKIM, and DMARC `p=reject` records are omitted from the DNS configuration.
- **Root Cause:** DNS and mail provider configuration procedures require formal documentation and verification.
- **Affected Files:** `docs/security/`
- **Target Phase:** Phase S8
- **Regression Test:** Automated DNS check script verifying SPF, DKIM, and DMARC alignment.

---

*Student research project. Not an official government system. Not safety-certified.*
