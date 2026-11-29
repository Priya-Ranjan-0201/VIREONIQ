# VIREONIQ Production Deployment Runbook

## Overview
This runbook provides the authoritative, step-by-step procedure for deploying VIREONIQ to a hardened production environment. Every step includes an explicit verification command to confirm success before moving to the next.

> **Disclaimer**: *Student research project. Not an official government system. Not safety-certified.*

---

## 1. Pre-Deployment Infrastructure Verification

### 1.1 Host Security & Kernel Parameters
- Docker Engine >= 26.0, Docker Compose >= 2.27
- Host firewall (`ufw` or cloud security groups) allowing inbound traffic **only** on ports 80 and 443. All database ports (5432, 6379, 6333) MUST remain closed to the public network.

**Verification command**:
```bash
sudo ufw status verbose
# Expected: Only ports 80/tcp and 443/tcp ALLOW in. Ports 5432, 6379, 6333 must NOT be open.
```

### 1.2 Secrets and Key Generation
Generate production RSA-2048 keypairs and cryptographic secrets:
```bash
python scripts/generate_keys.py --out-dir ./secrets
chmod 600 ./secrets/private_key.pem
chmod 644 ./secrets/public_key.pem
```

**Verification command**:
```bash
openssl rsa -in ./secrets/private_key.pem -check -noout
# Expected: RSA key ok
```

### 1.3 Production Environment File
Copy template and populate required credentials (rejecting all default passwords):
```bash
cp .env.example .env.production
chmod 600 .env.production
```

**Verification command**:
```bash
python -c "from core.config import settings; settings.validate_production_settings()"
# Expected: Clean exit 0 with no RuntimeError
```

---

## 2. Containerized Deployment Steps

### Step 2.1: Pre-Launch Encrypted Database Backup
If updating an existing production deployment, capture an encrypted snapshot:
```bash
bash deploy/backup_restore.sh backup
```

**Verification command**:
```bash
ls -lh /var/backups/vireoniq/*.dump.enc
# Expected: Non-empty encrypted dump file exists with timestamp.
```

### Step 2.2: Launch Isolated Internal Databases
Start internal data layer and wait for healthchecks:
```bash
docker compose -f deploy/docker-compose.prod.yml up -d postgres redis qdrant
```

**Verification command**:
```bash
docker compose -f deploy/docker-compose.prod.yml ps
# Expected: postgres, redis, and qdrant all show (healthy)
```

### Step 2.3: Execute Schema Migrations & Launch Application
Launch API backend and background task workers:
```bash
docker compose -f deploy/docker-compose.prod.yml up -d backend celery-worker
```

**Verification command**:
```bash
docker compose -f deploy/docker-compose.prod.yml logs --tail=50 backend | grep "sqlite_auto_init_complete\|Application startup complete"
# Expected: Application successfully connected to Postgres and started Uvicorn workers.
```

### Step 2.4: Launch Hardened Reverse Proxy (TLS & WAF)
Start Nginx reverse proxy with rate limiting and modern TLS:
```bash
docker compose -f deploy/docker-compose.prod.yml up -d reverse-proxy
```

**Verification command**:
```bash
curl -I -k https://localhost/health
# Expected: HTTP/2 200 with X-Content-Type-Options: nosniff and X-Frame-Options: DENY
```

---

## 3. Post-Deployment Verification (Smoke Test)

Run the automated production smoke test suite against the target URL:
```bash
python deploy/smoke_test.py --url https://api.vireoniq.com
```

**Expected Output**:
```
Results: 5/5 tests passed.
All critical operational endpoints, databases, metrics, and security headers verified.
```

---

## 4. Emergency Procedures

### 4.1 Unscheduled Maintenance Mode
To isolate the platform during an incident or database maintenance:
Set `MAINTENANCE_MODE=True` in `.env.production` and reload backend:
```bash
docker compose -f deploy/docker-compose.prod.yml exec backend kill -HUP 1
```
Verify all client traffic receives `503 Service Unavailable (MAINTENANCE_MODE)`.

### 4.2 Emergency Rollback
If critical errors or regressions occur post-release:
```bash
bash deploy/rollback.sh "v1.0.4"
```
The script gracefully rolls back the container tag, runs migrations downgrade if needed, and triggers the smoke test suite to confirm recovery.
