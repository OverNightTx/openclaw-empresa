-- ==============================================================================
-- MIGRATION: 002_multi_tenant_schema.sql
-- DESC: Add multi-tenant support with consultants table and consultant_id columns
-- IDEMPOTENT: YES (using IF NOT EXISTS)
-- REVERSIBLE: YES (see 002_multi_tenant_rollback.sql)
-- ==============================================================================

BEGIN;

-- ==============================================================================
-- TABLE: consultants (new)
-- ==============================================================================
CREATE TABLE IF NOT EXISTS consultants (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    slug VARCHAR(100) NOT NULL UNIQUE,
    logo_url TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL,

    CONSTRAINT slug_format CHECK (slug ~ '^[a-z0-9_-]+$')
);

-- Indexes on consultants
CREATE INDEX IF NOT EXISTS idx_consultants_slug ON consultants(slug);
CREATE INDEX IF NOT EXISTS idx_consultants_created_at ON consultants(created_at DESC);

-- ==============================================================================
-- TRIGGER: Auto-update updated_at for consultants
-- ==============================================================================
DROP TRIGGER IF EXISTS trigger_update_updated_at_consultants ON consultants;
CREATE TRIGGER trigger_update_updated_at_consultants
    BEFORE UPDATE ON consultants
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- ==============================================================================
-- Add consultant_id to users (if exists) — for ORM-based users table
-- ==============================================================================
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name = 'users' AND column_name = 'consultant_id') THEN
        RAISE NOTICE 'Column users.consultant_id already exists, skipping...';
    ELSE
        ALTER TABLE users ADD COLUMN consultant_id UUID REFERENCES consultants(id) ON DELETE CASCADE;
        CREATE INDEX IF NOT EXISTS idx_users_consultant_id ON users(consultant_id);
    END IF;
END $$;

-- ==============================================================================
-- Add consultant_id to clientes (if exists) — for SQL-based clients table
-- ==============================================================================
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name = 'clientes' AND column_name = 'consultant_id') THEN
        RAISE NOTICE 'Column clientes.consultant_id already exists, skipping...';
    ELSE
        ALTER TABLE clientes ADD COLUMN consultant_id UUID REFERENCES consultants(id) ON DELETE CASCADE;
        CREATE INDEX IF NOT EXISTS idx_clientes_consultant_id ON clientes(consultant_id);
    END IF;
END $$;

-- ==============================================================================
-- Add consultant_id to auditorias (if exists)
-- ==============================================================================
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name = 'auditorias' AND column_name = 'consultant_id') THEN
        RAISE NOTICE 'Column auditorias.consultant_id already exists, skipping...';
    ELSE
        ALTER TABLE auditorias ADD COLUMN consultant_id UUID REFERENCES consultants(id) ON DELETE CASCADE;
        CREATE INDEX IF NOT EXISTS idx_auditorias_consultant_id ON auditorias(consultant_id);
    END IF;
END $$;

-- ==============================================================================
-- Add consultant_id to audits (if exists) — for ORM-based audits table
-- ==============================================================================
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name = 'audits' AND column_name = 'consultant_id') THEN
        RAISE NOTICE 'Column audits.consultant_id already exists, skipping...';
    ELSE
        ALTER TABLE audits ADD COLUMN consultant_id UUID REFERENCES consultants(id) ON DELETE CASCADE;
        CREATE INDEX IF NOT EXISTS idx_audits_consultant_id ON audits(consultant_id);
    END IF;
END $$;

-- ==============================================================================
-- Add consultant_id to diagnosticos (if exists)
-- ==============================================================================
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name = 'diagnosticos' AND column_name = 'consultant_id') THEN
        RAISE NOTICE 'Column diagnosticos.consultant_id already exists, skipping...';
    ELSE
        ALTER TABLE diagnosticos ADD COLUMN consultant_id UUID REFERENCES consultants(id) ON DELETE CASCADE;
        CREATE INDEX IF NOT EXISTS idx_diagnosticos_consultant_id ON diagnosticos(consultant_id);
    END IF;
END $$;

-- ==============================================================================
-- Add consultant_id to sessions (if exists)
-- ==============================================================================
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name = 'sessions' AND column_name = 'consultant_id') THEN
        RAISE NOTICE 'Column sessions.consultant_id already exists, skipping...';
    ELSE
        ALTER TABLE sessions ADD COLUMN consultant_id UUID REFERENCES consultants(id) ON DELETE CASCADE;
        CREATE INDEX IF NOT EXISTS idx_sessions_consultant_id ON sessions(consultant_id);
    END IF;
END $$;

-- ==============================================================================
-- Add consultant_id to audit_findings (if exists) — for ORM-based findings
-- ==============================================================================
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name = 'audit_findings' AND column_name = 'consultant_id') THEN
        RAISE NOTICE 'Column audit_findings.consultant_id already exists, skipping...';
    ELSE
        ALTER TABLE audit_findings ADD COLUMN consultant_id UUID REFERENCES consultants(id) ON DELETE CASCADE;
        CREATE INDEX IF NOT EXISTS idx_audit_findings_consultant_id ON audit_findings(consultant_id);
    END IF;
END $$;

-- ==============================================================================
-- BACKFILL: Insert default consultant and backfill all tables
-- ==============================================================================

-- Insert default consultant (if not exists)
INSERT INTO consultants (id, name, slug, logo_url, created_at, updated_at)
VALUES (
    '00000000-0000-0000-0000-000000000001'::uuid,
    'Default Consultant',
    'default',
    NULL,
    NOW(),
    NOW()
)
ON CONFLICT (slug) DO NOTHING;

-- Backfill users.consultant_id
UPDATE users
SET consultant_id = '00000000-0000-0000-0000-000000000001'::uuid
WHERE consultant_id IS NULL;

-- Backfill clientes.consultant_id
UPDATE clientes
SET consultant_id = '00000000-0000-0000-0000-000000000001'::uuid
WHERE consultant_id IS NULL;

-- Backfill auditorias.consultant_id
UPDATE auditorias
SET consultant_id = '00000000-0000-0000-0000-000000000001'::uuid
WHERE consultant_id IS NULL;

-- Backfill audits.consultant_id
UPDATE audits
SET consultant_id = '00000000-0000-0000-0000-000000000001'::uuid
WHERE consultant_id IS NULL;

-- Backfill diagnosticos.consultant_id
UPDATE diagnosticos
SET consultant_id = '00000000-0000-0000-0000-000000000001'::uuid
WHERE consultant_id IS NULL;

-- Backfill sessions.consultant_id
UPDATE sessions
SET consultant_id = '00000000-0000-0000-0000-000000000001'::uuid
WHERE consultant_id IS NULL;

-- Backfill audit_findings.consultant_id
UPDATE audit_findings
SET consultant_id = '00000000-0000-0000-0000-000000000001'::uuid
WHERE consultant_id IS NULL;

COMMIT;

-- ==============================================================================
-- SUMMARY
-- ==============================================================================
-- Tables created: 1 (consultants)
-- Columns added: 7 (consultant_id on users, clientes, auditorias, audits, diagnosticos, sessions, audit_findings)
-- Indexes created: 8 (FK indexes for all new columns)
-- Data backfilled: All rows assigned consultant_id=1
-- Migration status: IDEMPOTENT ✓
-- Reversible: YES (use 002_multi_tenant_rollback.sql)
-- ==============================================================================
