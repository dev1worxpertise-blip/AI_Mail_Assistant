-- =============================================================================
-- Worxpertise AI Mail Assistant — PostgreSQL 16 Schema & RLS Isolation
-- =============================================================================
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Organizations / Tenants
CREATE TABLE IF NOT EXISTS organizations (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name            VARCHAR(255) NOT NULL,
    entra_tenant_id VARCHAR(128) UNIQUE,
    domain          VARCHAR(255) NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Users & RBAC
CREATE TABLE IF NOT EXISTS users (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    email           VARCHAR(320) NOT NULL UNIQUE,
    full_name       VARCHAR(255) NOT NULL,
    job_title       VARCHAR(255) DEFAULT '',
    department      VARCHAR(128) DEFAULT '',
    role            VARCHAR(32) NOT NULL DEFAULT 'member' CHECK (role IN ('admin', 'manager', 'member')),
    entra_oid       VARCHAR(128) UNIQUE,
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_login_at   TIMESTAMPTZ
);

-- User-specific Mailbox Connections (encrypted OAuth tokens)
CREATE TABLE IF NOT EXISTS mailbox_connections (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id                 UUID NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    provider                VARCHAR(32) NOT NULL DEFAULT 'mock' CHECK (provider IN ('graph', 'exchange_ews', 'mock')),
    mailbox_address         VARCHAR(320) NOT NULL,
    encrypted_access_token  TEXT,
    encrypted_refresh_token TEXT,
    token_expires_at        TIMESTAMPTZ,
    delta_link              TEXT,
    last_synced_at          TIMESTAMPTZ,
    status                  VARCHAR(32) NOT NULL DEFAULT 'connected',
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Emails (Inbox & Sent Items)
CREATE TABLE IF NOT EXISTS emails (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id             UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    external_id         VARCHAR(255) NOT NULL,
    conversation_id     VARCHAR(255) NOT NULL,
    folder              VARCHAR(32) NOT NULL CHECK (folder IN ('inbox', 'sent')),
    subject             TEXT NOT NULL DEFAULT '',
    sender_name         VARCHAR(255) DEFAULT '',
    sender_email        VARCHAR(320) NOT NULL,
    recipients_json     JSONB NOT NULL DEFAULT '[]'::jsonb,
    cc_json             JSONB NOT NULL DEFAULT '[]'::jsonb,
    body_raw            TEXT NOT NULL DEFAULT '',
    body_cleaned        TEXT NOT NULL DEFAULT '',
    received_at         TIMESTAMPTZ NOT NULL,
    is_read             BOOLEAN NOT NULL DEFAULT FALSE,
    is_automated        BOOLEAN NOT NULL DEFAULT FALSE,
    priority            VARCHAR(16) NOT NULL DEFAULT 'normal' CHECK (priority IN ('critical', 'high', 'normal', 'low')),
    category            VARCHAR(64) NOT NULL DEFAULT 'general',
    sentiment           VARCHAR(32) NOT NULL DEFAULT 'neutral',
    intent              VARCHAR(64) NOT NULL DEFAULT 'information',
    ai_summary          TEXT DEFAULT '',
    urgency_score       INTEGER NOT NULL DEFAULT 50 CHECK (urgency_score BETWEEN 0 AND 100),
    requires_reply      BOOLEAN NOT NULL DEFAULT FALSE,
    awaiting_response   BOOLEAN NOT NULL DEFAULT FALSE,
    is_escalation       BOOLEAN NOT NULL DEFAULT FALSE,
    action_items_json   JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (user_id, external_id)
);
CREATE INDEX IF NOT EXISTS idx_emails_user_folder_date ON emails(user_id, folder, received_at DESC);
CREATE INDEX IF NOT EXISTS idx_emails_user_conv ON emails(user_id, conversation_id);
CREATE INDEX IF NOT EXISTS idx_emails_user_priority ON emails(user_id, priority);

-- Personal Writing Style Profiles (multiple per user, strictly isolated)
CREATE TABLE IF NOT EXISTS writing_profiles (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id                 UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name                    VARCHAR(128) NOT NULL,
    description             TEXT DEFAULT '',
    is_default              BOOLEAN NOT NULL DEFAULT FALSE,
    preferred_tone          VARCHAR(32) NOT NULL DEFAULT 'professional',
    formality_score         INTEGER NOT NULL DEFAULT 70 CHECK (formality_score BETWEEN 0 AND 100),
    conversational_score    INTEGER NOT NULL DEFAULT 35 CHECK (conversational_score BETWEEN 0 AND 100),
    directness_score        INTEGER NOT NULL DEFAULT 60 CHECK (directness_score BETWEEN 0 AND 100),
    avg_sentence_length     DOUBLE PRECISION NOT NULL DEFAULT 15.0,
    avg_paragraphs          DOUBLE PRECISION NOT NULL DEFAULT 3.0,
    greeting_patterns_json  JSONB NOT NULL DEFAULT '[]'::jsonb,
    closing_patterns_json   JSONB NOT NULL DEFAULT '[]'::jsonb,
    frequent_phrases_json   JSONB NOT NULL DEFAULT '[]'::jsonb,
    vocabulary_prefs_json   JSONB NOT NULL DEFAULT '[]'::jsonb,
    phrases_to_use_json     JSONB NOT NULL DEFAULT '[]'::jsonb,
    phrases_to_avoid_json   JSONB NOT NULL DEFAULT '[]'::jsonb,
    writing_instructions    TEXT DEFAULT '',
    style_summary           TEXT DEFAULT '',
    sample_count            INTEGER NOT NULL DEFAULT 0,
    last_trained_at         TIMESTAMPTZ,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Training Sample Emails
CREATE TABLE IF NOT EXISTS style_sample_emails (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id             UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    profile_id          UUID REFERENCES writing_profiles(id) ON DELETE SET NULL,
    source              VARCHAR(32) NOT NULL CHECK (source IN ('sent_mailbox', 'uploaded', 'manual')),
    source_email_id     UUID REFERENCES emails(id) ON DELETE SET NULL,
    title               VARCHAR(255) NOT NULL DEFAULT '',
    raw_content         TEXT NOT NULL,
    cleaned_content     TEXT NOT NULL,
    excluded_reason     VARCHAR(128) DEFAULT '',
    included_in_training BOOLEAN NOT NULL DEFAULT TRUE,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Smart Response Drafts (Explicit Approval Required Before Send)
CREATE TABLE IF NOT EXISTS response_drafts (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id             UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    email_id            UUID NOT NULL REFERENCES emails(id) ON DELETE CASCADE,
    writing_profile_id  UUID REFERENCES writing_profiles(id) ON DELETE SET NULL,
    tone                VARCHAR(32) NOT NULL,
    purpose             VARCHAR(128) DEFAULT '',
    generated_body      TEXT NOT NULL,
    edited_body         TEXT NOT NULL,
    pipeline_trace_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    status              VARCHAR(32) NOT NULL DEFAULT 'draft' CHECK (status IN ('draft', 'approved', 'sent', 'discarded')),
    confirmation_token  VARCHAR(64) NOT NULL,
    approved_at         TIMESTAMPTZ,
    sent_at             TIMESTAMPTZ,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Response Feedback & Edit Learning Loop
CREATE TABLE IF NOT EXISTS response_feedback (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id             UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    draft_id            UUID NOT NULL REFERENCES response_drafts(id) ON DELETE CASCADE,
    rating              INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
    comment             TEXT DEFAULT '',
    was_edited          BOOLEAN NOT NULL DEFAULT FALSE,
    learned_notes       TEXT DEFAULT '',
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Follow-up Manager
CREATE TABLE IF NOT EXISTS follow_ups (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id             UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    email_id            UUID REFERENCES emails(id) ON DELETE SET NULL,
    contact_name        VARCHAR(255) NOT NULL,
    contact_email       VARCHAR(320) NOT NULL,
    subject             TEXT NOT NULL,
    reason              TEXT NOT NULL,
    due_date            TIMESTAMPTZ NOT NULL,
    status              VARCHAR(32) NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'snoozed', 'completed')),
    priority            VARCHAR(16) NOT NULL DEFAULT 'normal',
    suggested_draft     TEXT DEFAULT '',
    notes               TEXT DEFAULT '',
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_follow_ups_user_status_due ON follow_ups(user_id, status, due_date);

-- Commitment Tracker
CREATE TABLE IF NOT EXISTS commitments (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id             UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    email_id            UUID REFERENCES emails(id) ON DELETE SET NULL,
    title               TEXT NOT NULL,
    direction           VARCHAR(32) NOT NULL CHECK (direction IN ('made_by_me', 'owed_to_me', 'approval_pending')),
    counterparty_name   VARCHAR(255) DEFAULT '',
    counterparty_email  VARCHAR(320) DEFAULT '',
    due_date            TIMESTAMPTZ,
    status              VARCHAR(32) NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'in_progress', 'completed', 'overdue')),
    evidence_snippet    TEXT DEFAULT '',
    notes               TEXT DEFAULT '',
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_commitments_user_status_due ON commitments(user_id, status, due_date);

-- Daily Email Briefings
CREATE TABLE IF NOT EXISTS daily_briefings (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id             UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    briefing_date       DATE NOT NULL,
    headline            TEXT NOT NULL,
    executive_summary   TEXT NOT NULL,
    highlights_json     JSONB NOT NULL DEFAULT '[]'::jsonb,
    actions_json        JSONB NOT NULL DEFAULT '[]'::jsonb,
    metrics_json        JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (user_id, briefing_date)
);

-- Organization AI Configuration (encrypted API key, write-only)
CREATE TABLE IF NOT EXISTS system_ai_configs (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id     UUID NOT NULL UNIQUE REFERENCES organizations(id) ON DELETE CASCADE,
    provider            VARCHAR(32) NOT NULL DEFAULT 'local_heuristic',
    model_name          VARCHAR(128) NOT NULL DEFAULT 'worxpertise-local-agent-v1',
    endpoint_url        VARCHAR(512) DEFAULT '',
    encrypted_api_key   TEXT DEFAULT '',
    temperature         DOUBLE PRECISION NOT NULL DEFAULT 0.3,
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Immutable Audit Logs
CREATE TABLE IF NOT EXISTS audit_logs (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id     UUID REFERENCES organizations(id) ON DELETE SET NULL,
    user_id             UUID REFERENCES users(id) ON DELETE SET NULL,
    action              VARCHAR(64) NOT NULL,
    resource_type       VARCHAR(64) NOT NULL,
    resource_id         VARCHAR(128) DEFAULT '',
    status              VARCHAR(32) NOT NULL DEFAULT 'success',
    details_json        JSONB NOT NULL DEFAULT '{}'::jsonb,
    ip_address          VARCHAR(64) DEFAULT '',
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_audit_org_created ON audit_logs(organization_id, created_at DESC);

-- =============================================================================
-- Row-Level Security (Strict Per-User Isolation)
-- =============================================================================
ALTER TABLE emails ENABLE ROW LEVEL SECURITY;
ALTER TABLE writing_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE style_sample_emails ENABLE ROW LEVEL SECURITY;
ALTER TABLE response_drafts ENABLE ROW LEVEL SECURITY;
ALTER TABLE response_feedback ENABLE ROW LEVEL SECURITY;
ALTER TABLE follow_ups ENABLE ROW LEVEL SECURITY;
ALTER TABLE commitments ENABLE ROW LEVEL SECURITY;
ALTER TABLE daily_briefings ENABLE ROW LEVEL SECURITY;
ALTER TABLE mailbox_connections ENABLE ROW LEVEL SECURITY;

CREATE POLICY emails_user_isolation ON emails
    USING (user_id = NULLIF(current_setting('app.current_user_id', true), '')::uuid);
CREATE POLICY writing_profiles_user_isolation ON writing_profiles
    USING (user_id = NULLIF(current_setting('app.current_user_id', true), '')::uuid);
CREATE POLICY samples_user_isolation ON style_sample_emails
    USING (user_id = NULLIF(current_setting('app.current_user_id', true), '')::uuid);
CREATE POLICY drafts_user_isolation ON response_drafts
    USING (user_id = NULLIF(current_setting('app.current_user_id', true), '')::uuid);
CREATE POLICY feedback_user_isolation ON response_feedback
    USING (user_id = NULLIF(current_setting('app.current_user_id', true), '')::uuid);
CREATE POLICY followups_user_isolation ON follow_ups
    USING (user_id = NULLIF(current_setting('app.current_user_id', true), '')::uuid);
CREATE POLICY commitments_user_isolation ON commitments
    USING (user_id = NULLIF(current_setting('app.current_user_id', true), '')::uuid);
CREATE POLICY briefings_user_isolation ON daily_briefings
    USING (user_id = NULLIF(current_setting('app.current_user_id', true), '')::uuid);
CREATE POLICY mailbox_user_isolation ON mailbox_connections
    USING (user_id = NULLIF(current_setting('app.current_user_id', true), '')::uuid);
