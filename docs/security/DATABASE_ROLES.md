# Database Role Separation & Least-Privilege Architecture

> *Student research project. Not an official government system. Not safety-certified.*

## Overview
VIREONIQ strictly isolates database responsibilities between two separate PostgreSQL roles:
1. **`vireoniq_migrator` (DDL Role)**: Used strictly during continuous integration or deployment steps to run Alembic schema migrations. Owns schema objects and possesses `CREATE`, `ALTER`, `DROP` capabilities.
2. **`vireoniq_app` (DML Role)**: Used by the runtime FastAPI application connection pool (`DATABASE_URL`). Possesses strictly `SELECT`, `INSERT`, `UPDATE`, and `DELETE` permissions on application tables. **Does not own tables and is strictly forbidden from executing `DROP`, `ALTER`, or `TRUNCATE`.**

## Threat Mitigation
- **SQL Injection Blast Radius Containment**: If an injection vulnerability ever surfaced in runtime code, an attacker cannot drop database tables, alter column types, inject triggers, or truncate audit ledgers.
- **Accidental Runtime Schema Corruption**: Prevents accidental DDL execution at runtime.

## Provisioning Script
The provisioning commands are codified in `backend/db/roles_separation.sql`.

```bash
# Apply role separation as database superuser (postgres)
psql -U postgres -d vireoniq -f backend/db/roles_separation.sql
```

## Runtime Configuration
- **CI / Migration Runner**:
  ```bash
  DATABASE_URL=postgresql+asyncpg://vireoniq_migrator:${MIGRATOR_DB_PASSWORD}@${DB_HOST}:5432/vireoniq alembic upgrade head
  ```
- **Application Server**:
  ```bash
  DATABASE_URL=postgresql+asyncpg://vireoniq_app:${APP_DB_PASSWORD}@${DB_HOST}:5432/vireoniq
  ```
