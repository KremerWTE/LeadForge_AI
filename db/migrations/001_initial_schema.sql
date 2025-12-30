-- LeadForge Initial Schema
-- Version: 1.0.0
-- Description: Complete database schema for lead management, scoring, and AI page generation

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";  -- For fuzzy text search

-- ============================================================================
-- ENUM TYPES
-- ============================================================================

CREATE TYPE lead_stage AS ENUM (
    'new',
    'contacted',
    'qualified',
    'proposal',
    'negotiation',
    'won',
    'lost',
    'archived'
);

CREATE TYPE touch_type AS ENUM (
    'email',
    'call',
    'linkedin',
    'meeting',
    'other'
);

CREATE TYPE page_status AS ENUM (
    'draft',
    'review',
    'published',
    'archived'
);

CREATE TYPE source_type AS ENUM (
    'csv_import',
    'manual_entry',
    'api_sync',
    'crm_export',
    'form_submission'
);

-- ============================================================================
-- USERS TABLE
-- ============================================================================

CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email VARCHAR(255) NOT NULL UNIQUE,
    name VARCHAR(255) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    is_active BOOLEAN DEFAULT true,
    is_admin BOOLEAN DEFAULT false,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_users_email ON users(email);

-- ============================================================================
-- SOURCES TABLE (tracks where leads come from)
-- ============================================================================

CREATE TABLE sources (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) NOT NULL,
    source_type source_type NOT NULL,
    description TEXT,
    config JSONB DEFAULT '{}',  -- API keys, file paths, etc.
    created_by UUID REFERENCES users(id),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_sources_type ON sources(source_type);

-- ============================================================================
-- LEADS TABLE (core entity)
-- ============================================================================

CREATE TABLE leads (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),

    -- Core identifiers
    company_name VARCHAR(500) NOT NULL,
    normalized_company_name VARCHAR(500) NOT NULL,  -- Lowercase, trimmed for dedup
    domain VARCHAR(255),
    normalized_domain VARCHAR(255),  -- Lowercase, no protocol, no www

    -- Classification
    vertical VARCHAR(100),
    sub_vertical VARCHAR(100),

    -- Contact info (optional, user-provided)
    primary_contact_name VARCHAR(255),
    primary_contact_email VARCHAR(255),
    primary_contact_phone VARCHAR(50),

    -- Company info (from enrichment or user-provided)
    employee_count_range VARCHAR(50),  -- e.g., "10-50", "51-200"
    headquarters_location VARCHAR(255),
    description TEXT,

    -- Current state
    stage lead_stage DEFAULT 'new',
    current_score INTEGER DEFAULT 0 CHECK (current_score >= 0 AND current_score <= 100),
    score_updated_at TIMESTAMP WITH TIME ZONE,

    -- User notes
    notes TEXT,
    tags VARCHAR(50)[] DEFAULT '{}',

    -- Tracking
    source_id UUID REFERENCES sources(id),
    owner_id UUID REFERENCES users(id),
    created_by UUID REFERENCES users(id),

    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    last_touch_at TIMESTAMP WITH TIME ZONE,

    -- Uniqueness constraint (prevents duplicate leads)
    CONSTRAINT unique_company_domain UNIQUE (normalized_domain, normalized_company_name)
);

-- Indexes for common queries
CREATE INDEX idx_leads_stage ON leads(stage);
CREATE INDEX idx_leads_score ON leads(current_score DESC);
CREATE INDEX idx_leads_vertical ON leads(vertical);
CREATE INDEX idx_leads_domain ON leads(normalized_domain);
CREATE INDEX idx_leads_created ON leads(created_at DESC);
CREATE INDEX idx_leads_last_touch ON leads(last_touch_at DESC NULLS LAST);
CREATE INDEX idx_leads_owner ON leads(owner_id);
CREATE INDEX idx_leads_source ON leads(source_id);
CREATE INDEX idx_leads_tags ON leads USING GIN(tags);

-- Full-text search index
CREATE INDEX idx_leads_company_search ON leads USING GIN(
    to_tsvector('english', company_name || ' ' || COALESCE(description, ''))
);

-- ============================================================================
-- ENRICHMENT SNAPSHOTS (immutable records of enrichment data)
-- ============================================================================

CREATE TABLE enrichment_snapshots (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    lead_id UUID NOT NULL REFERENCES leads(id) ON DELETE CASCADE,

    -- Website analysis (user-provided scan results)
    has_website BOOLEAN,
    domain_parked BOOLEAN DEFAULT false,
    lighthouse_score INTEGER CHECK (lighthouse_score >= 0 AND lighthouse_score <= 100),
    lighthouse_details JSONB DEFAULT '{}',

    -- Technical signals
    has_ssl BOOLEAN,
    ssl_expiry DATE,
    cms_detected VARCHAR(100),
    cms_version VARCHAR(50),
    cms_outdated BOOLEAN DEFAULT false,
    tech_stack JSONB DEFAULT '[]',  -- Array of detected technologies

    -- Funnel/conversion signals
    has_contact_form BOOLEAN,
    has_chat_widget BOOLEAN,
    has_analytics BOOLEAN,
    analytics_providers VARCHAR(100)[] DEFAULT '{}',

    -- Social/presence
    social_links JSONB DEFAULT '{}',  -- {linkedin, twitter, facebook, etc.}

    -- Hiring signals (from permitted job board APIs)
    active_tech_jobs INTEGER DEFAULT 0,
    job_titles TEXT[] DEFAULT '{}',
    job_board_sources VARCHAR(100)[] DEFAULT '{}',

    -- Company data (from authorized sources)
    employee_count INTEGER,
    revenue_range VARCHAR(50),
    founded_year INTEGER,

    -- Raw data storage
    raw_data JSONB DEFAULT '{}',  -- Full API responses for debugging

    -- Metadata
    enrichment_source VARCHAR(100),  -- Which service/method was used
    captured_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    expires_at TIMESTAMP WITH TIME ZONE  -- When this data should be refreshed
);

CREATE INDEX idx_enrichment_lead ON enrichment_snapshots(lead_id);
CREATE INDEX idx_enrichment_captured ON enrichment_snapshots(captured_at DESC);
CREATE INDEX idx_enrichment_lead_latest ON enrichment_snapshots(lead_id, captured_at DESC);

-- ============================================================================
-- SCORING EVENTS (history of score calculations)
-- ============================================================================

CREATE TABLE scoring_events (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    lead_id UUID NOT NULL REFERENCES leads(id) ON DELETE CASCADE,
    enrichment_snapshot_id UUID REFERENCES enrichment_snapshots(id),

    -- Score result
    score INTEGER NOT NULL CHECK (score >= 0 AND score <= 100),
    previous_score INTEGER,

    -- Breakdown (array of reason codes with points)
    reason_codes JSONB NOT NULL DEFAULT '[]',
    -- Example: [{"code": "no_website", "points": 25, "explanation": "No website detected"}]

    -- Metadata
    scoring_model_version VARCHAR(20) DEFAULT 'v1.0',
    calculated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_scoring_lead ON scoring_events(lead_id);
CREATE INDEX idx_scoring_calculated ON scoring_events(calculated_at DESC);
CREATE INDEX idx_scoring_lead_latest ON scoring_events(lead_id, calculated_at DESC);

-- ============================================================================
-- GENERATED PAGES (AI-created landing pages)
-- ============================================================================

CREATE TABLE generated_pages (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    lead_id UUID NOT NULL REFERENCES leads(id) ON DELETE CASCADE,

    -- Page identity
    slug VARCHAR(100) NOT NULL UNIQUE,  -- URL-safe identifier

    -- AI-generated content (JSON structure)
    content JSONB NOT NULL,
    -- Structure: {headline, diagnosis, quick_wins[], case_study_teaser, cta_text, faqs[]}

    -- Generation context
    prompt_template_version VARCHAR(20) DEFAULT 'v1.0',
    llm_model VARCHAR(50),
    input_context JSONB,  -- What was sent to the LLM (for debugging/regeneration)

    -- Status
    status page_status DEFAULT 'draft',

    -- Review workflow
    reviewed_by UUID REFERENCES users(id),
    reviewed_at TIMESTAMP WITH TIME ZONE,
    review_notes TEXT,

    -- Versioning
    version INTEGER DEFAULT 1,
    previous_version_id UUID REFERENCES generated_pages(id),

    -- Timestamps
    generated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    published_at TIMESTAMP WITH TIME ZONE,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_pages_lead ON generated_pages(lead_id);
CREATE INDEX idx_pages_slug ON generated_pages(slug);
CREATE INDEX idx_pages_status ON generated_pages(status);

-- ============================================================================
-- PAGE RENDERS (analytics for page views)
-- ============================================================================

CREATE TABLE page_renders (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    page_id UUID NOT NULL REFERENCES generated_pages(id) ON DELETE CASCADE,

    -- Visitor info (anonymized)
    visitor_hash VARCHAR(64),  -- Hashed IP + user agent for unique visitor counting

    -- Request details
    ip_country VARCHAR(2),
    ip_region VARCHAR(100),
    user_agent TEXT,
    referrer TEXT,

    -- UTM tracking
    utm_source VARCHAR(100),
    utm_medium VARCHAR(100),
    utm_campaign VARCHAR(100),

    -- Engagement
    cta_clicked BOOLEAN DEFAULT false,
    cta_clicked_at TIMESTAMP WITH TIME ZONE,
    time_on_page_seconds INTEGER,

    -- Timestamp
    rendered_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_renders_page ON page_renders(page_id);
CREATE INDEX idx_renders_timestamp ON page_renders(rendered_at DESC);
CREATE INDEX idx_renders_visitor ON page_renders(visitor_hash);

-- ============================================================================
-- OUTREACH TOUCHES (manual logging of outreach activities)
-- ============================================================================

CREATE TABLE outreach_touches (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    lead_id UUID NOT NULL REFERENCES leads(id) ON DELETE CASCADE,

    -- Touch details
    touch_type touch_type NOT NULL,
    subject VARCHAR(500),
    body TEXT,
    notes TEXT,

    -- Response tracking
    got_response BOOLEAN DEFAULT false,
    response_sentiment VARCHAR(20),  -- positive, neutral, negative

    -- Scheduling
    occurred_at TIMESTAMP WITH TIME ZONE NOT NULL,
    follow_up_date DATE,

    -- Who did it
    created_by UUID REFERENCES users(id),

    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_touches_lead ON outreach_touches(lead_id);
CREATE INDEX idx_touches_occurred ON outreach_touches(occurred_at DESC);
CREATE INDEX idx_touches_type ON outreach_touches(touch_type);
CREATE INDEX idx_touches_followup ON outreach_touches(follow_up_date) WHERE follow_up_date IS NOT NULL;

-- ============================================================================
-- PIPELINE HISTORY (stage change log)
-- ============================================================================

CREATE TABLE pipeline_history (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    lead_id UUID NOT NULL REFERENCES leads(id) ON DELETE CASCADE,

    -- Stage change
    from_stage lead_stage,
    to_stage lead_stage NOT NULL,

    -- Context
    reason TEXT,
    changed_by UUID REFERENCES users(id),

    -- Timestamp
    changed_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_pipeline_lead ON pipeline_history(lead_id);
CREATE INDEX idx_pipeline_changed ON pipeline_history(changed_at DESC);
CREATE INDEX idx_pipeline_to_stage ON pipeline_history(to_stage);

-- ============================================================================
-- AUDIT LOGS (all significant changes)
-- ============================================================================

CREATE TABLE audit_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),

    -- What changed
    entity_type VARCHAR(50) NOT NULL,  -- 'lead', 'page', 'touch', etc.
    entity_id UUID NOT NULL,
    action VARCHAR(50) NOT NULL,  -- 'create', 'update', 'delete', 'stage_change', etc.

    -- Change details
    old_values JSONB,
    new_values JSONB,

    -- Who and when
    user_id UUID REFERENCES users(id),
    ip_address INET,
    user_agent TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_audit_entity ON audit_logs(entity_type, entity_id);
CREATE INDEX idx_audit_user ON audit_logs(user_id);
CREATE INDEX idx_audit_created ON audit_logs(created_at DESC);
CREATE INDEX idx_audit_action ON audit_logs(action);

-- ============================================================================
-- COMPUTED SCORE VIEW (real-time scoring based on latest enrichment)
-- ============================================================================

CREATE OR REPLACE VIEW lead_scores_computed AS
SELECT
    l.id as lead_id,
    l.company_name,
    l.domain,
    l.stage,
    l.vertical,
    -- Calculate score components
    LEAST(100,
        -- No website (25 points)
        CASE WHEN es.has_website = false OR es.domain_parked = true THEN 25 ELSE 0 END +
        -- Poor lighthouse score (up to 20 points)
        CASE
            WHEN es.lighthouse_score IS NULL THEN 0
            WHEN es.lighthouse_score < 30 THEN 20
            WHEN es.lighthouse_score < 50 THEN 15
            WHEN es.lighthouse_score < 70 THEN 8
            ELSE 0
        END +
        -- Tech issues (up to 15 points)
        LEAST(
            (CASE WHEN es.has_ssl = false THEN 8 ELSE 0 END) +
            (CASE WHEN es.cms_outdated = true THEN 7 ELSE 0 END),
            15
        ) +
        -- No contact form (10 points)
        CASE WHEN es.has_contact_form = false THEN 10 ELSE 0 END +
        -- No analytics (5 points)
        CASE WHEN es.has_analytics = false THEN 5 ELSE 0 END +
        -- Hiring signals (up to 15 points)
        LEAST(COALESCE(es.active_tech_jobs, 0) * 5, 15) +
        -- Company size sweet spot (up to 10 points)
        CASE
            WHEN es.employee_count BETWEEN 10 AND 50 THEN 10
            WHEN es.employee_count BETWEEN 51 AND 200 THEN 7
            ELSE 0
        END
    ) AS computed_score,
    es.id as enrichment_snapshot_id,
    es.captured_at as enrichment_date,
    es.lighthouse_score,
    es.has_website,
    es.has_ssl,
    es.has_contact_form,
    es.has_analytics,
    es.active_tech_jobs,
    es.employee_count
FROM leads l
LEFT JOIN LATERAL (
    SELECT * FROM enrichment_snapshots
    WHERE lead_id = l.id
    ORDER BY captured_at DESC
    LIMIT 1
) es ON true;

-- ============================================================================
-- HELPER FUNCTIONS
-- ============================================================================

-- Function to normalize domain (strip protocol, www, trailing slash)
CREATE OR REPLACE FUNCTION normalize_domain(raw_domain TEXT)
RETURNS TEXT AS $$
BEGIN
    IF raw_domain IS NULL THEN
        RETURN NULL;
    END IF;

    RETURN LOWER(
        REGEXP_REPLACE(
            REGEXP_REPLACE(
                REGEXP_REPLACE(raw_domain, '^https?://', ''),
                '^www\.', ''
            ),
            '/$', ''
        )
    );
END;
$$ LANGUAGE plpgsql IMMUTABLE;

-- Function to normalize company name
CREATE OR REPLACE FUNCTION normalize_company_name(raw_name TEXT)
RETURNS TEXT AS $$
BEGIN
    IF raw_name IS NULL THEN
        RETURN NULL;
    END IF;

    -- Lowercase, trim whitespace, remove common suffixes
    RETURN LOWER(
        TRIM(
            REGEXP_REPLACE(
                REGEXP_REPLACE(raw_name, '\s+(inc\.?|llc\.?|ltd\.?|corp\.?|co\.?)$', '', 'i'),
                '\s+', ' ', 'g'
            )
        )
    );
END;
$$ LANGUAGE plpgsql IMMUTABLE;

-- Trigger to auto-populate normalized fields on leads
CREATE OR REPLACE FUNCTION leads_normalize_trigger()
RETURNS TRIGGER AS $$
BEGIN
    NEW.normalized_domain := normalize_domain(NEW.domain);
    NEW.normalized_company_name := normalize_company_name(NEW.company_name);
    NEW.updated_at := NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER leads_before_insert_update
    BEFORE INSERT OR UPDATE ON leads
    FOR EACH ROW
    EXECUTE FUNCTION leads_normalize_trigger();

-- Trigger to update last_touch_at when a touch is added
CREATE OR REPLACE FUNCTION update_lead_last_touch()
RETURNS TRIGGER AS $$
BEGIN
    UPDATE leads
    SET last_touch_at = NEW.occurred_at
    WHERE id = NEW.lead_id
      AND (last_touch_at IS NULL OR last_touch_at < NEW.occurred_at);
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER touch_update_lead
    AFTER INSERT ON outreach_touches
    FOR EACH ROW
    EXECUTE FUNCTION update_lead_last_touch();

-- Trigger to log pipeline changes
CREATE OR REPLACE FUNCTION log_pipeline_change()
RETURNS TRIGGER AS $$
BEGIN
    IF OLD.stage IS DISTINCT FROM NEW.stage THEN
        INSERT INTO pipeline_history (lead_id, from_stage, to_stage)
        VALUES (NEW.id, OLD.stage, NEW.stage);
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER leads_stage_change
    AFTER UPDATE ON leads
    FOR EACH ROW
    EXECUTE FUNCTION log_pipeline_change();

-- ============================================================================
-- INITIAL DATA
-- ============================================================================

-- Create a default system user
INSERT INTO users (id, email, name, password_hash, is_admin)
VALUES (
    '00000000-0000-0000-0000-000000000001',
    'system@leadforge.local',
    'System',
    'NOLOGIN',
    true
);

-- Create default sources
INSERT INTO sources (id, name, source_type, description, created_by)
VALUES
    ('00000000-0000-0000-0000-000000000001', 'Manual Entry', 'manual_entry', 'Leads added manually through the UI', '00000000-0000-0000-0000-000000000001'),
    ('00000000-0000-0000-0000-000000000002', 'CSV Import', 'csv_import', 'Leads imported from CSV files', '00000000-0000-0000-0000-000000000001');
