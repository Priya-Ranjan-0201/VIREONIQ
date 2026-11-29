# VIREONIQ Secrets Inventory & Cryptographic Key Rotation Protocol

> **Governing Policy:** Rule A2.4 (Zero Committed Secrets & Compromise Response)  
> **Status:** Phase S0 Baseline Established  
> **Owner:** Security & DevOps Lead  
> **Classification:** Confidential — Internal Engineering Runbook

---

## 1. Secrets Inventory & Key Hierarchy

Every cryptographic key and credential used across VIREONIQ is assigned an owner, an operational scope, a rotation interval, and an automated verification procedure:

| Secret Identifier | Environment Variable | Cryptographic Algorithm / Type | Operational Scope | Rotation Interval | Owner | Zero-Downtime Support |
|:--|:--|:--|:--|:--: |:--|:--:|
| **JWT Access Signing Key** | `JWT_PRIVATE_KEY_PATH` / `JWT_PUBLIC_KEY_PATH` | RSA-4096 / RS256 | Issues candidate access tokens | 90 Days | Backend Lead | **Yes (JWKS `kid` rotation)** |
| **Session & CSRF Secret** | `SECRET_KEY` | Hex-encoded 256-bit entropy | Cookie signatures & CSRF tokens | 90 Days | Security Lead | Dual-key graceful grace period |
| **Credential Issuer Key** | `CREDENTIAL_SIGNING_KEY` | RSA-4096 / RS256 | Cryptographic skill passport badges | 180 Days | Architecture Lead | **Yes (Public Key JWKS registry)**|
| **PostgreSQL Root User** | `POSTGRES_PASSWORD` | Alphanumeric (>= 32 chars) | Primary relational database | 180 Days | DevOps Lead | Maintenance window required |
| **Redis Cache Password** | `REDIS_PASSWORD` | Alphanumeric (>= 32 chars) | Ephemeral cache & token blacklist | 180 Days | DevOps Lead | Dynamic `CONFIG SET requirepass` |
| **Razorpay API Secret** | `RAZORPAY_KEY_SECRET` | HMAC-SHA256 secret | Student subscription verification | On Demand / 180 Days | Finance / Ops | Dual webhook secrets in dashboard |
| **LLM Provider Keys** | `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, etc. | Provider API Tokens | Career AI & interview models | 90 Days | AI / MLOps | Instant hot-swap via env injection |
| **Transactional SMTP** | `SMTP_PASSWORD` / SendGrid | Restricted API Key | Password reset & notifications | 180 Days | Infrastructure | Instant hot-swap |

---

## 2. Compromised Historical Credentials Register

In compliance with Rule A2.4, an exhaustive audit of all 71 commits across the entire repository history identified the following test credentials that existed in early commits:

| Historical Secret | Commit Introduced | Component / Location | Risk Classification | Action Taken | Current Production Status |
|:--|:--:|:--|:---:|:---|:---|
| `admin@example.com` / `password` | Initial commits | `README.md` quickstart | **Compromised** | Removed in `0b1655e`; forbidden in production | **BLOCKED:** Startup rejects `password` in production |
| `SecurePassword@123!` | Commit `84b865db` | `scripts/seed_data.py` | **Compromised** | Restricted to local offline test fixture only | **BLOCKED:** Seed script disabled in production |
| `ci_postgres_password` | Commit `c13786c` | `.github/workflows/ci.yml` | **Ephemeral / Public** | Scoped strictly to ephemeral CI runner service | **ISOLATED:** Runner network destroys on job exit |
| `ci-test-secret-key-...` | Commit `c13786c` | `.github/workflows/ci.yml` | **Ephemeral / Public** | Hardcoded CI test secret | **BLOCKED:** Startup rejects default secrets in prod |

---

## 3. Step-by-Step Zero-Downtime Rotation Procedures

### 3.1 JWT Asymmetric Key Pair Rotation (RS256 with `kid`)

1. **Generate New RSA Key Pair**:
   ```bash
   # Generate 4096-bit RSA private key with current timestamp key-id
   openssl genpkey -algorithm RSA -out private_key_2026_q4.pem -pkeyopt rsa_keygen_bits:4096
   openssl rsa -pubout -in private_key_2026_q4.pem -out public_key_2026_q4.pem
   ```
2. **Publish New Public Key in JWKS Registry**:
   - Add the new public key to the JWKS verification registry (`api/api_v1/endpoints/auth.py`) with `kid="vireoniq-2026-q4"`.
   - Both the old public key (`kid="vireoniq-2026-q3"`) and new public key remain active for verification.
3. **Switch Active Signing Key**:
   - Update `JWT_PRIVATE_KEY_PATH` in production secret manager to point to `private_key_2026_q4.pem`.
   - New tokens are minted using `kid="vireoniq-2026-q4"`. Existing client access tokens minted under `q3` continue to verify until natural expiration (15 minutes).
4. **Retire Old Key**:
   - After the 15-minute access token window plus 7-day refresh window expires, remove the retired public key from the verification pool.

---

### 3.2 Database Password Rotation (PostgreSQL)

1. Connect to PostgreSQL cluster as administrative superuser (`postgres`).
2. Create or update secondary application user credentials:
   ```sql
   ALTER USER vireoniq_app WITH PASSWORD '<NEW_STRONG_32_CHAR_PASSWORD>';
   ```
3. Update production secret injection (`POSTGRES_PASSWORD`) in container orchestration.
4. Perform rolling restart of backend container replicas.
5. Verify health check passes on `/api/v1/health/live`.

---

### 3.3 Emergency Secret Compromise Playbook

If a secret is suspected of exposure:
1. **Immediate Revocation**: Revoke the exposed API token in the provider console (OpenAI, Anthropic, Razorpay, SendGrid).
2. **Generate Replacement**: Generate a fresh high-entropy key and inject into production environment variables.
3. **Restart API Replicas**: Execute rolling restart.
4. **Token Blacklist Purge**: Flush active user session tokens in Redis to force re-authentication if JWT private keys or `SECRET_KEY` are compromised.
5. **Incident Documentation**: Record event timeline in `INCIDENT_RESPONSE.md`.

---

*Student research project. Not an official government system. Not safety-certified.*
