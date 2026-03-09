-- Magari AiGENT Database Initialization Script
-- This script runs when the PostgreSQL container starts for the first time

-- Create extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Note: pgvector extension will be added via Alembic migration if needed
-- CREATE EXTENSION IF NOT EXISTS vector;

-- Grant privileges
GRANT ALL PRIVILEGES ON DATABASE magari_db TO magari;

-- ============================================================
-- USERS
-- ============================================================
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email VARCHAR(255) UNIQUE NOT NULL,
    phone_number VARCHAR(20) UNIQUE,
    full_name VARCHAR(255) NOT NULL,
    profile_photo_url VARCHAR(500),
    role VARCHAR(20) NOT NULL DEFAULT 'sales'
        CHECK (role IN ('sales', 'design', 'operations', 'leadership', 'admin', 'super_admin')),
    status VARCHAR(25) NOT NULL DEFAULT 'active'
        CHECK (status IN ('active', 'inactive', 'suspended', 'pending_verification')),
    department VARCHAR(100),
    job_title VARCHAR(100),
    access_brains JSONB,
    password_hash VARCHAR(255),
    email_verified BOOLEAN DEFAULT FALSE,
    preferred_language VARCHAR(10) DEFAULT 'en',
    extra_data JSONB,
    last_login_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_users_email ON users (email);
CREATE INDEX IF NOT EXISTS ix_users_phone_number ON users (phone_number);
CREATE INDEX IF NOT EXISTS ix_users_role ON users (role);
CREATE INDEX IF NOT EXISTS ix_users_status ON users (status);
CREATE INDEX IF NOT EXISTS ix_users_status_role ON users (status, role);

-- ============================================================
-- KNOWLEDGE DOCUMENTS
-- ============================================================
CREATE TABLE IF NOT EXISTS knowledge_documents (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    title VARCHAR(500) NOT NULL,
    description TEXT,
    file_name VARCHAR(500) NOT NULL,
    file_path VARCHAR(1000) NOT NULL,
    file_type VARCHAR(50) NOT NULL,
    file_size_bytes BIGINT NOT NULL,
    mime_type VARCHAR(100),
    brain VARCHAR(20) NOT NULL
        CHECK (brain IN ('product', 'materials', 'ergonomics', 'design', 'sops', 'training')),
    sensitivity VARCHAR(20) NOT NULL DEFAULT 'internal'
        CHECK (sensitivity IN ('public', 'internal', 'restricted', 'confidential')),
    status VARCHAR(20) NOT NULL DEFAULT 'uploading'
        CHECK (status IN ('uploading', 'processing', 'chunking', 'embedding', 'ready', 'error', 'archived')),
    processing_error TEXT,
    chunk_count INTEGER DEFAULT 0,
    total_tokens INTEGER DEFAULT 0,
    page_count INTEGER,
    tags JSONB,
    extra_metadata JSONB,
    uploaded_by_id UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    processed_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS ix_knowledge_documents_brain ON knowledge_documents (brain);
CREATE INDEX IF NOT EXISTS ix_knowledge_documents_status ON knowledge_documents (status);

-- ============================================================
-- DOCUMENT CHUNKS
-- ============================================================
CREATE TABLE IF NOT EXISTS document_chunks (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    document_id UUID NOT NULL REFERENCES knowledge_documents(id) ON DELETE CASCADE,
    content TEXT NOT NULL,
    token_count INTEGER DEFAULT 0,
    chunk_index INTEGER NOT NULL,
    page_number INTEGER,
    section_title VARCHAR(500),
    is_table BOOLEAN DEFAULT FALSE,
    table_data JSONB,
    image_paths JSONB,
    keywords JSONB,
    embedding_id VARCHAR(255),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_document_chunks_document_id ON document_chunks (document_id);

-- ============================================================
-- CONVERSATIONS
-- ============================================================
CREATE TABLE IF NOT EXISTS conversations (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    platform VARCHAR(50) DEFAULT 'web',
    status VARCHAR(20) NOT NULL DEFAULT 'active'
        CHECK (status IN ('active', 'waiting_input', 'completed', 'expired')),
    current_context VARCHAR(30) NOT NULL DEFAULT 'general'
        CHECK (current_context IN (
            'knowledge_query', 'product_inquiry', 'order_status',
            'design_consultation', 'sop_lookup', 'training_query', 'general'
        )),
    context_data JSONB,
    ai_context_summary TEXT,
    turn_count INTEGER DEFAULT 0,
    detected_language VARCHAR(10) DEFAULT 'en',
    last_message_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_conversations_user_id ON conversations (user_id);
CREATE INDEX IF NOT EXISTS ix_conversations_user_status ON conversations (user_id, status);
CREATE INDEX IF NOT EXISTS ix_conversations_last_message ON conversations (last_message_at);

-- ============================================================
-- MESSAGES
-- ============================================================
CREATE TABLE IF NOT EXISTS messages (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    conversation_id UUID NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    direction VARCHAR(10) NOT NULL CHECK (direction IN ('inbound', 'outbound')),
    message_type VARCHAR(10) NOT NULL DEFAULT 'text'
        CHECK (message_type IN ('text', 'document', 'system')),
    content TEXT,
    intent_detected VARCHAR(100),
    entities_extracted JSONB,
    citations JSONB,
    brain_used VARCHAR(50),
    confidence FLOAT,
    extra_data JSONB,
    status VARCHAR(10) NOT NULL DEFAULT 'sent'
        CHECK (status IN ('pending', 'sent', 'delivered', 'read', 'failed')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_messages_conversation_id ON messages (conversation_id);
CREATE INDEX IF NOT EXISTS ix_messages_created_at ON messages (created_at);

-- ============================================================
-- QUERY LOGS
-- ============================================================
CREATE TABLE IF NOT EXISTS query_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    query_text TEXT NOT NULL,
    query_brain VARCHAR(50),
    chunks_retrieved INTEGER DEFAULT 0,
    response_confidence FLOAT,
    response_time_ms INTEGER,
    response_text TEXT,
    citations JSONB,
    user_rating INTEGER,
    user_feedback TEXT,
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    conversation_id UUID REFERENCES conversations(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_query_logs_query_brain ON query_logs (query_brain);
CREATE INDEX IF NOT EXISTS ix_query_logs_user_id ON query_logs (user_id);
CREATE INDEX IF NOT EXISTS ix_query_logs_created_at ON query_logs (created_at);

-- ============================================================
-- AUDIT TRAIL
-- ============================================================
CREATE TABLE IF NOT EXISTS audit_trail (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    document_id UUID REFERENCES knowledge_documents(id) ON DELETE SET NULL,
    action VARCHAR(30) NOT NULL
        CHECK (action IN (
            'document_uploaded', 'document_processed', 'document_approved',
            'document_archived', 'query_executed', 'access_granted',
            'access_denied', 'user_login', 'settings_changed'
        )),
    actor_id UUID REFERENCES users(id) ON DELETE SET NULL,
    actor_name VARCHAR(255),
    actor_role VARCHAR(50),
    field_changed VARCHAR(100),
    old_value JSONB,
    new_value JSONB,
    notes TEXT,
    ip_address VARCHAR(45),
    user_agent VARCHAR(500),
    request_id VARCHAR(100),
    source VARCHAR(50),
    previous_hash VARCHAR(64),
    entry_hash VARCHAR(64) NOT NULL,
    timestamp TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_audit_trail_document_id ON audit_trail (document_id);
CREATE INDEX IF NOT EXISTS ix_audit_trail_action ON audit_trail (action);
CREATE INDEX IF NOT EXISTS ix_audit_trail_timestamp ON audit_trail (timestamp);

-- ============================================================
-- API SOURCES (External REST API integrations)
-- ============================================================
CREATE TABLE IF NOT EXISTS api_sources (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) NOT NULL,
    slug VARCHAR(255) UNIQUE NOT NULL,
    description TEXT,
    base_url VARCHAR(2048) NOT NULL,
    method VARCHAR(10) NOT NULL DEFAULT 'GET'
        CHECK (method IN ('GET', 'POST')),
    headers JSONB,
    query_template TEXT,
    timeout_seconds INTEGER NOT NULL DEFAULT 10,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_by_id UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_api_sources_slug ON api_sources (slug);
CREATE INDEX IF NOT EXISTS ix_api_sources_is_active ON api_sources (is_active);

-- ============================================================
-- MIGRATIONS (safe to run on existing databases)
-- ============================================================
-- Add image_paths column to document_chunks if not exists
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_name = 'document_chunks' AND column_name = 'image_paths'
    ) THEN
        ALTER TABLE document_chunks ADD COLUMN image_paths JSONB;
    END IF;
END $$;

-- Create api_sources table if not exists (for existing databases)
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.tables
        WHERE table_name = 'api_sources'
    ) THEN
        CREATE TABLE api_sources (
            id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
            name VARCHAR(255) NOT NULL,
            slug VARCHAR(255) UNIQUE NOT NULL,
            description TEXT,
            base_url VARCHAR(2048) NOT NULL,
            method VARCHAR(10) NOT NULL DEFAULT 'GET'
                CHECK (method IN ('GET', 'POST')),
            headers JSONB,
            query_template TEXT,
            timeout_seconds INTEGER NOT NULL DEFAULT 10,
            is_active BOOLEAN NOT NULL DEFAULT TRUE,
            created_by_id UUID REFERENCES users(id) ON DELETE SET NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        );
        CREATE INDEX IF NOT EXISTS ix_api_sources_slug ON api_sources (slug);
        CREATE INDEX IF NOT EXISTS ix_api_sources_is_active ON api_sources (is_active);
    END IF;
END $$;
