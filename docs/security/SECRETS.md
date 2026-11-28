# VIREONIQ: Secrets Inventory, Key Management & Rotation Runbooks
*Phase S9 Cryptographic Lifecycle & Blast Radius Assessment*

---

## 1. Secrets Inventory & Blast Radius Analysis

| Secret Name | Environment Variable | Cryptographic Type | Primary Owner | Rotation Interval | Blast Radius if Leaked | Zero-Downtime Rotation Procedure |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **JWT Access Signing Key** | `JWT_PRIVATE_KEY` / `PRIVATE_KEY_PATH` | RSA-4096 / RS256 | Backend Lead | 90 Days | Critical: Attacker can forge valid candidate or recruiter access tokens. | **Yes:** Dual-key verification via `JWT_PREVIOUS_PUBLIC_KEY`. |
| **Session Secret Key** | `SECRET_KEY` | 256-bit Hex | Security Lead | 90 Days | High: Attacker can forge legacy CSRF or session cookies. | **Yes:** Graceful dual-secret rollover window. |
| **Database Credentials** | `POSTGRES_USER`, `POSTGRES_PASSWORD` | Alphanumeric (>= 32 chars) | DevOps Lead | 180 Days | Critical: Direct read/write access to PostgreSQL user tables. | **Yes:** Blue/Green user rotation (`vireoniq_app_blue` / `vireoniq_app_green`). |
| **Redis Cache Password** | `REDIS_PASSWORD` | Alphanumeric (>= 32 chars) | DevOps Lead | 180 Days | High: Attacker can read cached session metadata or tamper with rate limits. | **Yes:** Dynamic Redis `CONFIG SET requirepass` update. |
| **Qdrant Vector API Key** | `QDRANT_API_KEY` | High-Entropy Token | MLOps Lead | 180 Days | High: Direct read/query access to candidate vector embeddings. | **Yes:** Issue new key in Qdrant cluster before revoking old key. |
| **Razorpay / Stripe Secret**| `RAZORPAY_KEY_SECRET` | HMAC-SHA256 Secret | Finance Ops | 180 Days | High: Attacker can forge payment webhook events to activate enterprise subscriptions. | **Yes:** Dual webhook secrets configured in merchant dashboard. |
| **AWS S3 Access Keys** | `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` | IAM Credentials | Infrastructure | 90 Days | High: Direct read/write to resume upload storage bucket. | **Yes:** Create second IAM access key, deploy, verify, delete old key. |
| **LLM Provider API Keys** | `GEMINI_API_KEY`, `DEEPSEEK_API_KEY`, `OPENAI_API_KEY` | Vendor Bearer Tokens | AI Lead | 90 Days | Medium: Financial loss via unauthorized external API consumption. | **Yes:** Hot-swap environment variables with provider kill switch backup. |

---

## 2. Zero-Downtime JWT Key Rotation Protocol

VIREONIQ implements dual-key verification in `backend/core/security.py`. When rotating RSA-4096 JWT keys:

### Step 1: Generate New Keypair
```bash
openssl genpkey -algorithm RSA -out /secrets/jwt_new_private.pem -pkeyopt rsa_keygen_bits:4096
openssl rsa -pubout -in /secrets/jwt_new_private.pem -out /secrets/jwt_new_public.pem
chmod 600 /secrets/jwt_new_private.pem
```

### Step 2: Configure Dual-Key Verification
In staging / production environment variables:
```env
# New key becomes active signer
JWT_PRIVATE_KEY_PATH=/secrets/jwt_new_private.pem
JWT_PUBLIC_KEY_PATH=/secrets/jwt_new_public.pem

# Previous key retained for fallback verification of existing active tokens
JWT_PREVIOUS_PUBLIC_KEY_PATH=/secrets/jwt_old_public.pem
```

### Step 3: Rolling Deployment & Grace Period
- Deploy the updated configuration to cluster nodes.
- Any new token is signed using `jwt_new_private.pem`.
- Existing candidate sessions signed with `jwt_old_public.pem` remain 100% valid during the 30-minute access token lifetime.
- After 60 minutes (2x access token expiration window), safely remove `JWT_PREVIOUS_PUBLIC_KEY_PATH`. Zero users are logged out.

---

## 3. Zero-Downtime Database Credential Rotation Runbook

To rotate relational database credentials without dropping connections:

1. **Create Alternate Role in PostgreSQL:**
   ```sql
   CREATE ROLE vireoniq_app_green WITH LOGIN PASSWORD 'new_secure_random_pw_2026';
   GRANT vireoniq_dml TO vireoniq_app_green;
   ```
2. **Update Application Connection String:**
   Set `DATABASE_URL=postgresql+asyncpg://vireoniq_app_green:new_secure_random_pw_2026@postgres:5432/vireoniq` and perform rolling restart of API containers.
3. **Verify Health:**
   Confirm `/api/v1/health` returns `healthy` across all instances.
4. **Deprecate Old Role:**
   ```sql
   REVOKE CONNECT ON DATABASE vireoniq FROM vireoniq_app_blue;
   DROP ROLE vireoniq_app_blue;
   ```

---
*Student research project. Not an official government system. Not safety-certified.*
