# VIREONIQ Formal Security Risk Register & Phase Prioritization Matrix (Phase S1)

> **Document Version:** 1.0.0  
> **Phase:** S1 — Threat Model and Abuse Cases  
> **Risk Scoring Formula:** $\text{Risk Score} = \text{Likelihood } (1\text{--}5) \times \text{Impact } (1\text{--}5)$  
> **Risk Tiers:**  
> - **CRITICAL (Score 15–25):** Immediate exploitability or severe financial/data loss. Must remediate in Phase S2.  
> - **HIGH (Score 10–14):** Major risk to privacy, data integrity, or service availability. Remediate in Phases S2–S6.  
> - **MEDIUM (Score 5–9):** Moderate risk requiring defense-in-depth hardening. Remediate in Phases S7–S10.  
> - **LOW (Score 1–4):** Defense-in-depth, hygiene, and monitoring. Remediate in Phases S11–S14.

---

## 1. Master Risk Register

| Risk ID | Threat Scenario / Vulnerability | Finding Ref | Likelihood (1-5) | Impact (1-5) | Risk Score (1-25) | Severity Tier | Risk Owner | Planned Control & Remediation | Residual Risk | Target Phase |
|:--|:---|:---:|:---:|:---:|:---:|:---:|:---|:---|:---|:---:|
| **R-01** | Unthrottled credential stuffing and LLM budget draining | `SEC-001` | 5 | 5 | **25** | **CRITICAL** | Backend Lead | Distributed Redis rate limiting with per-route decorators and default fallback caps. | Minor network jitter under burst. | **Phase S2** |
| **R-02** | Access token exfiltration via client-side XSS from `localStorage` | `SEC-003` | 4 | 5 | **20** | **CRITICAL** | Security Lead | Migrate Bearer tokens to `HttpOnly; Secure; SameSite=Lax` cookies with CSRF double-submit protection. | Requires strict browser cookie compliance. | **Phase S2** |
| **R-03** | Rate limit evasion and proxy IP blocking due to unvalidated `X-Forwarded-For` | `SEC-002` | 4 | 4 | **16** | **CRITICAL** | DevOps Lead | Configure trusted reverse proxy IP allowlist and ASGI `ProxyHeadersMiddleware`. | Misconfigured upstream proxy IP. | **Phase S2** |
| **R-04** | Candidate PII transmission to external LLM providers | `SEC-009` | 4 | 4 | **16** | **CRITICAL** | AI / MLOps | Universal choke-point PII redactor intercepting all prompts before outbound dispatch. | Obfuscated names or novel entities. | **Phase S5** |
| **R-05** | Silent mock fallback desynchronizes token revocation and rate limits | `SEC-004` | 3 | 5 | **15** | **CRITICAL** | Backend Lead | Remove silent fallback in production; fail closed with HTTP 503 and readiness probe failure. | Temporary availability degradation. | **Phase S2** |
| **R-06** | Cross-tenant data breach (IDOR / BOLA) between universities | `SEC-017` | 3 | 5 | **15** | **CRITICAL** | Backend Lead | Universal SQLAlchemy query tenant filtering and automated 100% OpenAPI authorization matrix in CI. | Edge cases in complex joins. | **Phase S3** |
| **R-07** | Memory exhaustion DoS via unbuffered 500MB resume upload | `SEC-006` | 4 | 3 | **12** | **HIGH** | Backend Lead | Stream length enforcement prior to RAM buffering, magic-byte checks, and worker memory limits. | Legitimate large portfolios rejected. | **Phase S2** |
| **R-08** | Code sandbox escape or host resource starvation from untrusted code | `SEC-008` | 3 | 4 | **12** | **HIGH** | DevOps Lead | Docker compose isolated network (`network_mode: none`), cgroup limits (0.5 CPU, 256MB RAM), 5s timeout. | Advanced zero-day container escape. | **Phase S6** |
| **R-09** | Cryptographic signature bypass via `python-jose` vulnerability | `SEC-007` | 3 | 4 | **12** | **HIGH** | Security Lead | Replace `python-jose` with actively maintained `PyJWT` or `authlib` with pinned RS256 algorithm. | Session re-authentication requirement. | **Phase S2** |
| **R-10** | Unencrypted resume files lost or exposed on ephemeral container disk | `SEC-005` | 3 | 4 | **12** | **HIGH** | Infrastructure | Encrypted object storage (S3/MinIO) with AES-256, 15-min signed URLs, and account deletion lifecycle hooks. | S3 credential leakage. | **Phase S2** |
| **R-11** | Prompt injection attacks manipulating automated ATS scoring | `SEC-009` | 4 | 3 | **12** | **HIGH** | AI / MLOps | Dual-validation heuristics, non-printable text stripping, inert prompt boundaries, structured JSON extraction. | Sophisticated semantic injections. | **Phase S5** |
| **R-12** | Client-side XSS and clickjacking due to missing SPA security headers | `SEC-012` | 3 | 3 | **9** | **MEDIUM** | Frontend Lead | Enforce strict Content Security Policy, `frame-ancestors 'none'`, and HSTS on Nginx / Cloudflare edge. | Legacy browser incompatibility. | **Phase S7** |
| **R-13** | WebSocket JWT token leakage into server access logs | `SEC-011` | 3 | 3 | **9** | **MEDIUM** | Backend Lead | Deprecate query string token authentication in favor of short-lived single-use ticket mechanism. | Client upgrade required. | **Phase S2** |
| **R-14** | Database superuser account used for standard application queries | `SEC-017` | 2 | 4 | **8** | **MEDIUM** | DBA / DevOps | Separate DDL migration role from DML application runtime role (`vireoniq_app`). | Migration workflow complexity. | **Phase S3** |
| **R-15** | Server-Side Request Forgery (SSRF) via portfolio and webhook fetchers | `SEC-008` | 2 | 4 | **8** | **MEDIUM** | Backend Lead | Strict private IP / cloud metadata resolver filter, disabled HTTP redirects, and dedicated outbound network. | Delayed external link fetching. | **Phase S4** |
| **R-16** | Unmonitored API reconnaissance and lack of intrusion alarms | `SEC-019` | 3 | 2 | **6** | **MEDIUM** | Security Lead | Deploy canary honeytokens and structured security audit alerts on high-frequency 4xx/5xx spikes. | Alert fatigue if thresholds too low. | **Phase S11**|

---

## 2. Hardening Phase Prioritization Roadmap

Based on the empirical Risk Scores above, the subsequent engineering phases are prioritized as follows:

```mermaid
flowchart LR
    S2["Phase S2 (Score 12-25)\nCritical & High Fixes\n(Rate limits, Auth, Uploads, Mocks)"]
    S3["Phase S3 (Score 8-15)\nDeep Auth & Authz Matrix\n(RBAC, IDOR, Lifecycle, DDL Roles)"]
    S4["Phase S4 (Score 8-12)\nInput, Output & Parsers\n(Injection, SSRF, Deserialization)"]
    S5["Phase S5 (Score 12-16)\nAI & LLM Security\n(PII Chokepoint, Prompt Injection)"]
    S6["Phase S6 (Score 12)\nCode Execution Sandbox\n(Network & Cgroup Isolation)"]
    S7["Phase S7 (Score 9)\nBrowser & Frontend Security\n(CSP, Headers, Bundle Scans)"]
    S8["Phase S8-S10 (Score 5-9)\nEdge, Secrets & Supply Chain\n(WAF, Cloudflare, Key Rotation)"]
    S11["Phase S11-S15 (Score 1-6)\nDetection, Verification & Go-Live\n(ZAP, ASVS, Deploy Runbook)"]

    S2 --> S3 --> S4 --> S5 --> S6 --> S7 --> S8 --> S11
```

1. **Phase S2 (Top Priority — Score 12 to 25):** Address immediate critical threats: apply real Redis-backed rate limiting (`SEC-001`), configure trusted proxy headers (`SEC-002`), migrate access tokens from `localStorage` to secure cookies (`SEC-003`), eliminate silent mock fallbacks (`SEC-004`), enforce streaming upload bounds and magic-byte checks (`SEC-006`), replace `python-jose` (`SEC-007`), and move resumes to encrypted storage (`SEC-005`).
2. **Phase S3 (Score 8 to 15):** Comprehensive authorization matrix (100% route coverage), BOLA/IDOR prevention, account lifecycle hardening (verification, reset, MFA, deletion), and least-privilege database roles.
3. **Phase S4 (Score 8 to 12):** Input/output validation, SQL/NoSQL injection defense, SSRF resolution filters, request timeouts, and error message scrubbing.
4. **Phase S5 (Score 12 to 16):** AI & LLM defense in depth: universal PII redaction choke point, prompt injection barriers, token spend budgets, and vector store tenant isolation.
5. **Phase S6 (Score 12):** Hardened Judge0 code sandbox with zero egress and cgroup limits, or server-side disablement.
6. **Phase S7 (Score 9):** Browser defense: strict Content Security Policy, HTTP security headers, production bundle sanitization, and clickjacking defense.
7. **Phases S8–S10 (Score 5 to 9):** Edge WAF and Cloudflare origin protection, secrets inventory and rotation procedures, and dependency lockfile hashing.
8. **Phases S11–S15 (Score 1 to 6):** Structured audit logging, honeytokens, adversarial DAST verification, OWASP ASVS Level 2 compliance matrix, deployment artifacts, and the final Go/No-Go report.

---

*Student research project. Not an official government system. Not safety-certified.*
