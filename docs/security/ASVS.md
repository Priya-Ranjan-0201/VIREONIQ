# VIREONIQ: OWASP ASVS Level 2 & API Security Top 10 Verification Matrix
*Application Security Verification Standard (v4.0.3) Compliance Audit*

---

## 1. Scope & Standard Overview
This document records an item-by-item verification walkthrough of the **OWASP Application Security Verification Standard (ASVS) Level 2** (applicable to applications processing sensitive personal, educational, and employment records) and the **OWASP API Security Top 10 (2023)**.

**Evaluation Key:**
- **PASS:** Verified by automated regression tests and static/dynamic scans.
- **ACCEPTED_RISK:** Documented architectural boundary with explicit mitigation.
- **N/A:** Not applicable to the VIREONIQ architecture.

---

## 2. OWASP ASVS Level 2 Verification Matrix

### V1: Architecture, Design and Threat Modeling
| Requirement | Description | Status | Evidence & Control File |
| :--- | :--- | :---: | :--- |
| **1.1.1** | Threat modeling covering STRIDE and data flow diagrams. | **PASS** | `docs/THREAT_MODEL.md` and `docs/security/RISK_REGISTER.md`. |
| **1.1.2** | Defense in depth across all tiers (Browser, Edge, API, DB). | **PASS** | Multi-layer rate limiting, input validation, DB role segregation. |
| **1.1.5** | Architecture defines trust boundaries and data classifications. | **PASS** | Strict tenant isolation in Qdrant and PostgreSQL schemas. |

### V2: Authentication Verification Standard
| Requirement | Description | Status | Evidence & Control File |
| :--- | :--- | :---: | :--- |
| **2.1.1** | Password minimum length (>= 8 chars) and no truncation. | **PASS** | `backend/schemas/auth.py` and Argon2id hashing. |
| **2.1.2** | Reject known breached/common passwords. | **PASS** | `backend/services/auth_service.py` password strength validator. |
| **2.2.1** | Protection against credential stuffing and brute force. | **PASS** | SlowAPI per-IP/user rate limiting (`backend/core/rate_limit.py`). |
| **2.4.1** | Multi-Factor Authentication (RFC 6238 TOTP). | **PASS** | `backend/core/mfa.py` and `tests/test_phase_s3_auth_and_rbac.py`. |
| **2.4.4** | Single-use cryptographically hashed MFA backup codes. | **PASS** | Argon2id backup code hashing and single-use burn mechanism. |
| **2.5.1** | Single-use, short-lived password reset tokens (< 15 mins). | **PASS** | 15-minute expiration, JTI tracking in Redis, session revocation. |

### V3: Session Management Verification Standard
| Requirement | Description | Status | Evidence & Control File |
| :--- | :--- | :---: | :--- |
| **3.1.1** | Session tokens not exposed in URLs or GET parameters. | **PASS** | Tokens transferred strictly via headers and HttpOnly cookies. |
| **3.2.1** | Cookies use `Secure`, `HttpOnly`, and `SameSite` flags. | **PASS** | `backend/api/deps.py` cookie configuration. |
| **3.3.1** | Session invalidation upon logout across all devices. | **PASS** | `SET user_session_revoked_before:{user_id}` in Redis. |
| **3.4.1** | Refresh token rotation with reuse detection. | **PASS** | `backend/services/auth_service.py` refresh token lifecycle. |

### V4: Access Control Verification Standard
| Requirement | Description | Status | Evidence & Control File |
| :--- | :--- | :---: | :--- |
| **4.1.1** | Least privilege enforced on all API endpoints. | **PASS** | `backend/api/deps.py` role dependencies (`Student`, `Recruiter`, `Admin`). |
| **4.1.2** | Defense against IDOR / Broken Object Level Authorization. | **PASS** | Scoped queries filtering by `current_user.id` / `tenant_id`. |
| **4.1.3** | Automated Authorization Matrix test coverage. | **PASS** | `docs/security/AUTH_MATRIX.md` (340 FastAPI operations analyzed). |

### V5: Validation, Sanitization and Encoding
| Requirement | Description | Status | Evidence & Control File |
| :--- | :--- | :---: | :--- |
| **5.1.1** | Parameterized queries everywhere (No raw SQL concatenation). | **PASS** | `scripts/audit_sql.py` static scan (100% SQLAlchemy parameterized). |
| **5.1.2** | Server-Side Request Forgery (SSRF) validation. | **PASS** | `backend/core/ssrf.py` blocking RFC 1918, loopback, and metadata IPs. |
| **5.1.4** | JSON bomb / recursive parser DoS protection. | **PASS** | `backend/core/json_security.py` enforcing max depth of 10 levels. |
| **5.3.1** | Output encoding and XSS prevention. | **PASS** | Pydantic JSON serialization and 0 `dangerouslySetInnerHTML` instances. |

### V6: Stored Cryptography
| Requirement | Description | Status | Evidence & Control File |
| :--- | :--- | :---: | :--- |
| **6.2.1** | Strong password hashing algorithm (Argon2id). | **PASS** | `passlib` Argon2id with memory cost and parallelism tuning. |
| **6.2.2** | Strong token signing algorithm (RSA-4096 / RS256). | **PASS** | Asymmetric keypair verification in `backend/core/security.py`. |
| **6.4.1** | Cryptographic secret rotation procedures. | **PASS** | `docs/security/SECRETS.md` dual-key JWT rotation runbook. |

### V7: Error Handling and Logging
| Requirement | Description | Status | Evidence & Control File |
| :--- | :--- | :---: | :--- |
| **7.1.1** | No sensitive stack traces or internal paths exposed in production. | **PASS** | `backend/main.py` masked global exception handler with `request_id`. |
| **7.2.1** | Structured audit logging of security-relevant events. | **PASS** | `backend/core/audit.py` (`log_security_event`). |
| **7.2.2** | Automatic scrubbing of passwords, tokens, and PII from log streams. | **PASS** | `scrub_metadata()` recursively redacts credentials and PII. |

### V8: Data Protection
| Requirement | Description | Status | Evidence & Control File |
| :--- | :--- | :---: | :--- |
| **8.1.1** | PII redaction before third-party gateway dispatch. | **PASS** | `backend/core/pii_redactor.py` choke point in `orchestrator.py`. |
| **8.2.1** | Sensitive data deletion upon account closure. | **PASS** | `delete_user_resumes` removing physical storage files. |

### V9: Communication Security
| Requirement | Description | Status | Evidence & Control File |
| :--- | :--- | :---: | :--- |
| **9.1.1** | Enforce TLS 1.3/1.2 with HSTS. | **PASS** | `Strict-Transport-Security: max-age=31536000; includeSubDomains; preload`. |
| **9.2.1** | Zero unencrypted internal database/cache communication. | **PASS** | Ephemeral network namespace and SSL configurations. |

### V10: Malicious Code Search
| Requirement | Description | Status | Evidence & Control File |
| :--- | :--- | :---: | :--- |
| **10.1.1** | Prohibition of untrusted Python deserialization (pickle, joblib). | **PASS** | `backend/core/model_safety.py` and Bandit SAST verification. |

### V11: Business Logic
| Requirement | Description | Status | Evidence & Control File |
| :--- | :--- | :---: | :--- |
| **11.1.1** | Anti-automation and rate limiting on sensitive business flows. | **PASS** | SlowAPI per-route limits on payments, LLMs, and resets. |
| **11.1.2** | Financial entitlement integrity. | **PASS** | Razorpay HMAC-SHA256 signature verification in `payments.py`. |

### V12: File and Resource Handling
| Requirement | Description | Status | Evidence & Control File |
| :--- | :--- | :---: | :--- |
| **12.1.1** | Strict file size limit before buffering. | **PASS** | 5MB hard byte limit stream check in `resume_service.py`. |
| **12.1.2** | File type verification via magic bytes. | **PASS** | Magic-byte checks (`%PDF-`, `PK\x03\x04`). |
| **12.2.1** | PDF decompression bomb protection. | **PASS** | `MAX_PDF_PAGES = 50` limit in `resume_parser.py`. |

### V13: API and Web Service
| Requirement | Description | Status | Evidence & Control File |
| :--- | :--- | :---: | :--- |
| **13.1.1** | Strict CORS policy allowing only authorized origins. | **PASS** | `backend/main.py` CORSMiddleware configuration. |
| **13.1.2** | Content-Type header enforcement and anti-MIME sniffing. | **PASS** | `X-Content-Type-Options: nosniff`. |

### V14: Configuration
| Requirement | Description | Status | Evidence & Control File |
| :--- | :--- | :---: | :--- |
| **14.1.1** | Production boot fails on weak or missing secrets. | **PASS** | `settings.validate_production_settings()`. |
| **14.2.1** | Non-root container runtime. | **PASS** | `USER appuser` (UID 1000) in Dockerfile. |

---

## 3. OWASP API Security Top 10 (2023) Matrix

| OWASP API ID | Category | Status | Control Implementation |
| :--- | :--- | :---: | :--- |
| **API1:2023** | Broken Object Level Authorization (BOLA) | **PASS** | `current_user.id` and `tenant_id` mandatory in all SQL & Qdrant filters. |
| **API2:2023** | Broken Authentication | **PASS** | RFC 6238 TOTP, Argon2id, RS256 JWT, HttpOnly cookies, session revocation. |
| **API3:2023** | Broken Object Property Level Authorization | **PASS** | Pydantic response models filter out internal fields and password hashes. |
| **API4:2023** | Unrestricted Resource Consumption | **PASS** | SlowAPI rate limits, 32KB prompt caps, 64KB code limits, 5MB upload caps. |
| **API5:2023** | Broken Function Level Authorization (BFLA) | **PASS** | Role dependencies (`require_admin`, `get_current_active_user`). |
| **API6:2023** | Unrestricted Access to Sensitive Business Flows | **PASS** | Per-route limits on login, registration, and password reset. |
| **API7:2023** | Server-Side Request Forgery (SSRF) | **PASS** | Socket IP resolution check against private/cloud metadata in `ssrf.py`. |
| **API8:2023** | Security Misconfiguration | **PASS** | Strict CSP, HSTS, no sourcemaps, server_tokens off in NGINX. |
| **API9:2023** | Improper Inventory Management | **PASS** | Swagger/ReDoc docs disabled in production; versioned `/api/v1/` routes. |
| **API10:2023**| Unsafe Consumption of APIs | **PASS** | PII redaction choke point, timeout limits, and provider circuit breakers. |

---
*Student research project. Not an official government system. Not safety-certified.*
