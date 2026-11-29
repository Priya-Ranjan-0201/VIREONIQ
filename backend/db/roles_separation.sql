-- VIREONIQ PostgreSQL Database Role Separation (Least Privilege Defense)
-- DDL-only role (for Alembic migrations) vs DML-only role (for runtime application)
-- Rule: The app user MUST NOT own tables or have DROP / ALTER / TRUNCATE permissions.

-- 1. Create Roles
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'vireoniq_migrator') THEN
        CREATE ROLE vireoniq_migrator WITH LOGIN PASSWORD 'CHANGE_IN_PRODUCTION_MIGRATOR_SECRET';
    END IF;

    IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'vireoniq_app') THEN
        CREATE ROLE vireoniq_app WITH LOGIN PASSWORD 'CHANGE_IN_PRODUCTION_APP_SECRET';
    END IF;
END
$$;

-- 2. Lock down schema public
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
REVOKE ALL ON SCHEMA public FROM vireoniq_app;

-- 3. Configure DDL Migrator Privileges (Migrations Runner)
GRANT CONNECT ON DATABASE vireoniq TO vireoniq_migrator;
GRANT ALL ON SCHEMA public TO vireoniq_migrator;
GRANT ALL ON ALL TABLES IN SCHEMA public TO vireoniq_migrator;
GRANT ALL ON ALL SEQUENCES IN SCHEMA public TO vireoniq_migrator;
ALTER DEFAULT PRIVILEGES FOR ROLE vireoniq_migrator IN SCHEMA public GRANT ALL ON TABLES TO vireoniq_migrator;
ALTER DEFAULT PRIVILEGES FOR ROLE vireoniq_migrator IN SCHEMA public GRANT ALL ON SEQUENCES TO vireoniq_migrator;

-- 4. Configure DML App Privileges (Runtime Application Runner)
GRANT CONNECT ON DATABASE vireoniq TO vireoniq_app;
GRANT USAGE ON SCHEMA public TO vireoniq_app;

-- Grant standard CRUD operations only (NO DROP, NO ALTER, NO TRUNCATE)
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO vireoniq_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO vireoniq_app;

-- Ensure future tables created by the migrator automatically grant DML-only permissions to vireoniq_app
ALTER DEFAULT PRIVILEGES FOR ROLE vireoniq_migrator IN SCHEMA public 
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO vireoniq_app;

ALTER DEFAULT PRIVILEGES FOR ROLE vireoniq_migrator IN SCHEMA public 
    GRANT USAGE, SELECT ON SEQUENCES TO vireoniq_app;

-- 5. Verification queries
-- Run to confirm permissions:
-- SELECT table_name, privilege_type FROM information_schema.role_table_grants WHERE grantee = 'vireoniq_app';
