## Phase S2: Critical and High Security Fixes

### 1. What Changed
- **Rate Limiting & Proxy IP Defense**:
  - `backend/core/proxy.py`: Added `get_trusted_client_ip` with configurable `TRUSTED_PROXIES` allowlist. Prevents spoofing via arbitrary `X-Forwarded-For` headers.
  - `backend/core/rate_limit.py`: Standardized SlowAPI limiter with custom `rate_limit_key_func` (user-first, IP-fallback) and standardized 429 response handler returning `Retry-After` header and structured JSON.
  - `backend/main.py`: Configured Redis-backed rate limiting in production, registered custom 429 handler.
  - Enforced endpoint limits on auth endpoints (`/login` 5/min, `/register` 5/min, `/refresh` 30/min, password reset 3/hr and 5/hr, email verify 10/min, account deletion 5/hr), and file upload endpoints (10/min).
- **Fail-Closed Stance**:
  - `backend/core/redis.py`: In production (`ENVIRONMENT == 'production'`), `SafeRedis` strictly raises `ConnectionError` if Redis is unavailable or unconfigured, completely preventing silent in-memory fallback.
  - `backend/core/qdrant.py`: In production, fails closed with `RuntimeError` if Qdrant vector database is unreachable.
  - `backend/api/api_v1/endpoints/advanced_modes.py`: WebSockets refuse connection in production if JWT is passed via query string instead of subprotocols/headers.
- **Session & Cookie Security**:
  - `backend/api/deps.py`: `get_current_user` extracts JWT from `access_token` HttpOnly cookie or Authorization Bearer header.
  - `backend/api/api_v1/endpoints/auth.py`: Sets `access_token` and `refresh_token` as `HttpOnly`, `Secure`, `SameSite=Lax` cookies. Deletes both on logout.
- **File Upload Security & Streaming Hard Limits**:
  - `backend/services/resume_service.py`: Added `read_and_validate_file_stream` reading in 64KB chunks up to hard 5MB cap (returns 413 if exceeded), inspects magic bytes for PDF (`%PDF-`) and DOCX (`PK\x03\x04`), scopes uploads to per-user subdirectories. Added `delete_user_resumes`.
  - `backend/api/api_v1/endpoints/resume_builder.py`: `parse_resume_file` now uses streamed chunk validation and strict magic byte verification.
- **Dependency Audit Fixes**:
  - `frontend/package.json`: Removed unused `jspdf` and `html2canvas` packages, fixing 3 Critical npm vulnerabilities.
- **Tests**:
  - `backend/tests/test_phase_s2_hardening.py`: 7 regression tests verifying proxy spoofing defense, Redis fail-closed, Qdrant fail-closed, magic-byte validation, polyglot rejection, 5MB stream cap, and 429 rate limiting.

### 2. Findings Addressed
- **SEC-001 (Critical - Missing Rate Limiting)**: Fully resolved with per-endpoint and global SlowAPI limits.
- **SEC-002 (High - Proxy IP Spoofing)**: Fully resolved with `TRUSTED_PROXIES` validation in `backend/core/proxy.py`.
- **SEC-003 (High - Fail-Open Mock Fallbacks)**: Fully resolved with fail-closed production checks in Redis and Qdrant.
- **SEC-004 (High - Frontend In-Memory JWT & Sensitive Storage)**: Resolved by adding `HttpOnly`, `Secure`, `SameSite=Lax` cookie support.
- **SEC-005 (High - Unrestricted File Upload & Memory Bombing)**: Resolved by streaming 64KB chunks with 5MB cap and magic byte inspection.
- **SEC-006 (Critical/High - npm Audit CVEs)**: Resolved by removing vulnerable legacy libraries.

### 3. Evidence
- Backend test suite: 19 passed (`tests/test_phase_s2_hardening.py`, `tests/test_auth_security.py`, `tests/test_security_hardening.py`).
- Frontend test suite: 22 passed across 8 test suites.
- CI Workflow: Triggered on `secure/phase-2-critical-and-high-fixes`.

### 4. Residual Risk
- Full RBAC matrix, IDOR/BOLA verification across all resources, and MFA/TOTP to be completed in Phase S3.

> *Student research project. Not an official government system. Not safety-certified.*
