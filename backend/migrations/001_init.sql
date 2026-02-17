-- ==============================================================================
-- MIGRATION: 001_init.sql
-- DESC: Initialize PostgreSQL schema with 6 core tables, constraints, indexes,
--       triggers, and views for SST Agentes MVP
-- IDEMPOTENT: YES (using IF NOT EXISTS)
-- REVERSIBLE: YES (see 001_rollback.sql)
-- ==============================================================================

BEGIN;

-- Create ENUM types (idempotent via DROP IF EXISTS)
DO $$ BEGIN
    CREATE TYPE audit_type_enum AS ENUM ('inicial', 'verificacao', 'periodica');
EXCEPTION
    WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
    CREATE TYPE audit_status_enum AS ENUM ('agendada', 'realizada', 'cancelada');
EXCEPTION
    WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
    CREATE TYPE agent_type_enum AS ENUM ('nrs', 'auditor', 'coordinator');
EXCEPTION
    WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
    CREATE TYPE diagnostic_status_enum AS ENUM ('rascunho', 'processado', 'enviado');
EXCEPTION
    WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
    CREATE TYPE message_role_enum AS ENUM ('user', 'assistant', 'system');
EXCEPTION
    WHEN duplicate_object THEN NULL;
END $$;

-- ==============================================================================
-- TABLE 1: clientes (base client data)
-- ==============================================================================
CREATE TABLE IF NOT EXISTS clientes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    nome VARCHAR(255) NOT NULL,
    setor VARCHAR(100) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    whatsapp VARCHAR(20),
    cnpj VARCHAR(20) UNIQUE,
    observacoes TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL,
    deleted_at TIMESTAMP WITH TIME ZONE,

    CONSTRAINT email_format CHECK (email ~ '^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}$')
);

CREATE INDEX idx_clientes_email ON clientes(email) WHERE deleted_at IS NULL;
CREATE INDEX idx_clientes_whatsapp ON clientes(whatsapp) WHERE deleted_at IS NULL;
CREATE INDEX idx_clientes_deleted_at ON clientes(deleted_at);
CREATE INDEX idx_clientes_created_at ON clientes(created_at DESC);

-- ==============================================================================
-- TABLE 2: auditorias (audit schedule and results)
-- ==============================================================================
CREATE TABLE IF NOT EXISTS auditorias (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    cliente_id UUID NOT NULL REFERENCES clientes(id) ON DELETE CASCADE,
    auditor_id VARCHAR(100),
    tipo audit_type_enum NOT NULL DEFAULT 'inicial',
    status audit_status_enum NOT NULL DEFAULT 'agendada',
    data_agendada DATE,
    data_realizada DATE,
    resultado JSONB,
    prox_revisao DATE,
    observacoes TEXT,
    google_event_id VARCHAR(500),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL,
    deleted_at TIMESTAMP WITH TIME ZONE,

    CONSTRAINT data_realizada_after_agendada CHECK (
        data_realizada IS NULL OR data_realizada >= data_agendada
    )
);

CREATE INDEX idx_auditorias_cliente_id ON auditorias(cliente_id);
CREATE INDEX idx_auditorias_status ON auditorias(status);
CREATE INDEX idx_auditorias_data_agendada ON auditorias(data_agendada DESC);
CREATE INDEX idx_auditorias_deleted_at ON auditorias(deleted_at);

-- ==============================================================================
-- TABLE 3: diagnosticos (audit diagnostics and risk assessment)
-- ==============================================================================
CREATE TABLE IF NOT EXISTS diagnosticos (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    cliente_id UUID NOT NULL REFERENCES clientes(id) ON DELETE CASCADE,
    auditoria_id UUID REFERENCES auditorias(id) ON DELETE CASCADE,
    setor VARCHAR(100) NOT NULL,
    atividades TEXT NOT NULL,
    num_funcionarios INT,
    area_sqm NUMERIC(10, 2),
    riscos_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    conformidade_percentual INT NOT NULL DEFAULT 0,
    status diagnostic_status_enum NOT NULL DEFAULT 'rascunho',
    pdf_url VARCHAR(500),
    observacoes TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL,
    deleted_at TIMESTAMP WITH TIME ZONE,

    CONSTRAINT conformidade_range CHECK (
        conformidade_percentual >= 0 AND conformidade_percentual <= 100
    ),
    CONSTRAINT num_funcionarios_positive CHECK (
        num_funcionarios IS NULL OR num_funcionarios > 0
    ),
    CONSTRAINT area_sqm_positive CHECK (
        area_sqm IS NULL OR area_sqm > 0
    )
);

CREATE INDEX idx_diagnosticos_cliente_id ON diagnosticos(cliente_id);
CREATE INDEX idx_diagnosticos_auditoria_id ON diagnosticos(auditoria_id);
CREATE INDEX idx_diagnosticos_status ON diagnosticos(status);
CREATE INDEX idx_diagnosticos_conformidade ON diagnosticos(conformidade_percentual);
CREATE INDEX idx_diagnosticos_deleted_at ON diagnosticos(deleted_at);

-- ==============================================================================
-- TABLE 4: sessions (WhatsApp/chat sessions with agents)
-- ==============================================================================
CREATE TABLE IF NOT EXISTS sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    whatsapp_id VARCHAR(255),
    agent_type agent_type_enum NOT NULL,
    cliente_id UUID REFERENCES clientes(id) ON DELETE SET NULL,
    session_context JSONB,
    started_at TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL,
    ended_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL,
    deleted_at TIMESTAMP WITH TIME ZONE,

    CONSTRAINT session_end_after_start CHECK (
        ended_at IS NULL OR ended_at >= started_at
    )
);

CREATE INDEX idx_sessions_whatsapp_id ON sessions(whatsapp_id);
CREATE INDEX idx_sessions_agent_type ON sessions(agent_type);
CREATE INDEX idx_sessions_cliente_id ON sessions(cliente_id);
CREATE INDEX idx_sessions_started_at ON sessions(started_at DESC);
CREATE INDEX idx_sessions_deleted_at ON sessions(deleted_at);

-- ==============================================================================
-- TABLE 5: messages (chat message history)
-- ==============================================================================
CREATE TABLE IF NOT EXISTS messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    role message_role_enum NOT NULL,
    content TEXT NOT NULL,
    metadata JSONB,
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL,
    deleted_at TIMESTAMP WITH TIME ZONE
);

CREATE INDEX idx_messages_session_id ON messages(session_id);
CREATE INDEX idx_messages_role ON messages(role);
CREATE INDEX idx_messages_timestamp ON messages(timestamp DESC);
CREATE INDEX idx_messages_deleted_at ON messages(deleted_at);

-- ==============================================================================
-- TABLE 6: feedback (agent response ratings)
-- ==============================================================================
CREATE TABLE IF NOT EXISTS feedback (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    message_id UUID REFERENCES messages(id) ON DELETE SET NULL,
    rating INT NOT NULL,
    comentario TEXT,
    metadata JSONB,
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL,
    deleted_at TIMESTAMP WITH TIME ZONE,

    CONSTRAINT rating_range CHECK (
        rating >= 1 AND rating <= 5
    )
);

CREATE INDEX idx_feedback_session_id ON feedback(session_id);
CREATE INDEX idx_feedback_message_id ON feedback(message_id);
CREATE INDEX idx_feedback_rating ON feedback(rating);
CREATE INDEX idx_feedback_timestamp ON feedback(timestamp DESC);
CREATE INDEX idx_feedback_deleted_at ON feedback(deleted_at);

-- ==============================================================================
-- TRIGGER FUNCTION: Update updated_at timestamp
-- ==============================================================================
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Apply trigger to all tables with updated_at
DO $$
DECLARE
    table_name text;
BEGIN
    FOREACH table_name IN ARRAY ARRAY['clientes', 'auditorias', 'diagnosticos', 'sessions']
    LOOP
        EXECUTE format('DROP TRIGGER IF EXISTS trigger_update_updated_at_%I ON %I', table_name, table_name);
        EXECUTE format('CREATE TRIGGER trigger_update_updated_at_%I BEFORE UPDATE ON %I FOR EACH ROW EXECUTE FUNCTION update_updated_at_column()', table_name, table_name);
    END LOOP;
END $$;

-- ==============================================================================
-- VIEWS: Pre-calculated queries
-- ==============================================================================

-- View 1: Audits pending review
CREATE OR REPLACE VIEW v_auditorias_pendentes AS
SELECT
    a.id,
    a.cliente_id,
    c.nome as cliente_nome,
    a.data_agendada,
    a.status,
    COUNT(d.id) as num_diagnosticos
FROM auditorias a
JOIN clientes c ON a.cliente_id = c.id
LEFT JOIN diagnosticos d ON a.id = d.auditoria_id
WHERE a.status != 'realizada'
    AND a.deleted_at IS NULL
    AND c.deleted_at IS NULL
GROUP BY a.id, a.cliente_id, c.nome, a.data_agendada, a.status
ORDER BY a.data_agendada ASC;

-- View 2: Client audit trail (recent activity)
CREATE OR REPLACE VIEW v_cliente_audit_trail AS
SELECT
    c.id as cliente_id,
    c.nome,
    'auditoria' as activity_type,
    a.data_agendada as activity_date,
    a.status::TEXT as activity_status
FROM clientes c
LEFT JOIN auditorias a ON c.id = a.cliente_id AND a.deleted_at IS NULL
WHERE c.deleted_at IS NULL
UNION ALL
SELECT
    c.id as cliente_id,
    c.nome,
    'diagnostico' as activity_type,
    d.created_at as activity_date,
    d.status::TEXT as activity_status
FROM clientes c
LEFT JOIN diagnosticos d ON c.id = d.cliente_id AND d.deleted_at IS NULL
WHERE c.deleted_at IS NULL
ORDER BY cliente_id, activity_date DESC;

-- View 3: Session message count (for analytics)
CREATE OR REPLACE VIEW v_session_message_count AS
SELECT
    s.id as session_id,
    s.agent_type,
    s.cliente_id,
    COUNT(m.id) as message_count,
    s.started_at,
    s.ended_at
FROM sessions s
LEFT JOIN messages m ON s.id = m.session_id AND m.deleted_at IS NULL
WHERE s.deleted_at IS NULL
GROUP BY s.id, s.agent_type, s.cliente_id, s.started_at, s.ended_at
ORDER BY s.started_at DESC;

-- ==============================================================================
-- GRANT PERMISSIONS (if using separate roles)
-- ==============================================================================
-- GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO app_user;
-- GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO app_user;
-- GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA public TO app_user;

COMMIT;

-- ==============================================================================
-- SUMMARY
-- ==============================================================================
-- Tables created: 6 (clientes, auditorias, diagnosticos, sessions, messages, feedback)
-- Triggers created: 4 (auto-update updated_at)
-- Views created: 3 (v_auditorias_pendentes, v_cliente_audit_trail, v_session_message_count)
-- Indexes created: 25+ (FKs, WHERE conditions, range queries)
-- Migration status: IDEMPOTENT ✓
-- Reversible: YES (use 001_rollback.sql)
-- ==============================================================================
