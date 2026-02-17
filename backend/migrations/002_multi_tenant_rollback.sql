-- ==============================================================================
-- ROLLBACK: 002_multi_tenant_rollback.sql
-- DESC: Rollback multi-tenant schema changes
-- IDEMPOTENT: YES
-- ==============================================================================

BEGIN;

-- Drop consultant_id columns (and their indexes/triggers will cascade)
ALTER TABLE IF EXISTS users DROP COLUMN IF EXISTS consultant_id CASCADE;
ALTER TABLE IF EXISTS clientes DROP COLUMN IF EXISTS consultant_id CASCADE;
ALTER TABLE IF EXISTS auditorias DROP COLUMN IF EXISTS consultant_id CASCADE;
ALTER TABLE IF EXISTS audits DROP COLUMN IF EXISTS consultant_id CASCADE;
ALTER TABLE IF EXISTS diagnosticos DROP COLUMN IF EXISTS consultant_id CASCADE;
ALTER TABLE IF EXISTS sessions DROP COLUMN IF EXISTS consultant_id CASCADE;
ALTER TABLE IF EXISTS audit_findings DROP COLUMN IF EXISTS consultant_id CASCADE;

-- Drop consultants table
DROP TABLE IF EXISTS consultants CASCADE;

COMMIT;

-- ==============================================================================
-- SUMMARY
-- ==============================================================================
-- Columns dropped: 7 (consultant_id from users, clientes, auditorias, audits, diagnosticos, sessions, audit_findings)
-- Tables dropped: 1 (consultants)
-- Indexes dropped: 8 (all consultant_id indexes dropped automatically)
-- Migration status: IDEMPOTENT ✓
-- ==============================================================================
