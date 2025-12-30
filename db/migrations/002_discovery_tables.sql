-- LeadForge Discovery Tables
-- Version: 1.0.0
-- Description: Tables for AI-powered lead discovery and leadership enrichment

-- ============================================================================
-- ENUM TYPES
-- ============================================================================

CREATE TYPE discovery_status AS ENUM (
    'pending',
    'running',
    'completed',
    'failed'
);

CREATE TYPE lead_rating AS ENUM (
    'unrated',
    'good',
    'potential',
    'bad',
    'archived'
);

CREATE TYPE data_source AS ENUM (
    'sec_edgar',
    'crunchbase',
    'apollo',
    'zoominfo',
    'clearbit',
    'linkedin_export',
    'manual_search',
    'business_registry',
    'web_enrichment'
);

-- ============================================================================
-- DISCOVERY SEARCHES (saved search configurations)
-- ============================================================================

CREATE TABLE discovery_searches (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),

    -- Search name and description
    name VARCHAR(255) NOT NULL,
    description TEXT,

    -- Search parameters (stored as JSON for flexibility)
    parameters JSONB NOT NULL DEFAULT '{}',
    -- Example structure:
    -- {
    --   "industries": ["Technology", "Healthcare"],
    --   "min_employees": 50,
    --   "max_employees": 500,
    --   "min_revenue": 1000000,
    --   "max_revenue": 100000000,
    --   "headquarters_states": ["CA", "TX", "NY"],
    --   "headquarters_countries": ["US"],
    --   "keywords": ["SaaS", "B2B"],
    --   "exclude_keywords": ["nonprofit"],
    --   "founded_after": 2010,
    --   "has_website": true,
    --   "public_company": false
    -- }

    -- Execution settings
    max_results INTEGER DEFAULT 50 CHECK (max_results > 0 AND max_results <= 100),
    auto_enrich_leadership BOOLEAN DEFAULT true,

    -- Status tracking
    status discovery_status DEFAULT 'pending',
    last_run_at TIMESTAMP WITH TIME ZONE,
    results_count INTEGER DEFAULT 0,

    -- Ownership
    created_by UUID REFERENCES users(id),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_discovery_searches_status ON discovery_searches(status);
CREATE INDEX idx_discovery_searches_created ON discovery_searches(created_at DESC);

-- ============================================================================
-- DISCOVERED COMPANIES (raw results before converting to leads)
-- ============================================================================

CREATE TABLE discovered_companies (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    search_id UUID NOT NULL REFERENCES discovery_searches(id) ON DELETE CASCADE,

    -- Company identification
    company_name VARCHAR(500) NOT NULL,
    normalized_company_name VARCHAR(500) NOT NULL,
    domain VARCHAR(255),
    normalized_domain VARCHAR(255),

    -- Data from discovery source
    data_source data_source NOT NULL,
    source_id VARCHAR(255),  -- ID from the source (SEC CIK, Crunchbase UUID, etc.)

    -- Company details
    industry VARCHAR(255),
    sub_industry VARCHAR(255),
    description TEXT,

    -- Size metrics
    employee_count INTEGER,
    employee_range VARCHAR(50),
    revenue_amount BIGINT,  -- In USD cents for precision
    revenue_range VARCHAR(50),

    -- Location
    headquarters_city VARCHAR(255),
    headquarters_state VARCHAR(100),
    headquarters_country VARCHAR(100),

    -- Company metadata
    founded_year INTEGER,
    is_public BOOLEAN DEFAULT false,
    stock_ticker VARCHAR(20),

    -- Website analysis (populated by enrichment)
    website_exists BOOLEAN,
    website_tech_stack JSONB DEFAULT '[]',
    has_leadership_page BOOLEAN,
    leadership_page_url TEXT,

    -- Leadership (populated by enrichment)
    leadership JSONB DEFAULT '[]',
    -- Example: [{"name": "John Doe", "title": "CTO", "linkedin_url": "..."}]

    -- Rating and tracking
    rating lead_rating DEFAULT 'unrated',
    rating_notes TEXT,
    rated_by UUID REFERENCES users(id),
    rated_at TIMESTAMP WITH TIME ZONE,

    -- Conversion tracking
    converted_to_lead_id UUID REFERENCES leads(id),
    converted_at TIMESTAMP WITH TIME ZONE,

    -- Raw data from source
    raw_data JSONB DEFAULT '{}',

    -- Timestamps
    discovered_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    enriched_at TIMESTAMP WITH TIME ZONE,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    -- Prevent duplicates within same search
    CONSTRAINT unique_company_per_search UNIQUE (search_id, normalized_domain, normalized_company_name)
);

CREATE INDEX idx_discovered_search ON discovered_companies(search_id);
CREATE INDEX idx_discovered_rating ON discovered_companies(rating);
CREATE INDEX idx_discovered_domain ON discovered_companies(normalized_domain);
CREATE INDEX idx_discovered_industry ON discovered_companies(industry);
CREATE INDEX idx_discovered_employees ON discovered_companies(employee_count);
CREATE INDEX idx_discovered_revenue ON discovered_companies(revenue_amount);
CREATE INDEX idx_discovered_converted ON discovered_companies(converted_to_lead_id) WHERE converted_to_lead_id IS NOT NULL;

-- ============================================================================
-- LEADERSHIP CONTACTS (detailed leadership info)
-- ============================================================================

CREATE TABLE leadership_contacts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    discovered_company_id UUID NOT NULL REFERENCES discovered_companies(id) ON DELETE CASCADE,

    -- Contact details
    full_name VARCHAR(255) NOT NULL,
    first_name VARCHAR(100),
    last_name VARCHAR(100),
    title VARCHAR(255) NOT NULL,

    -- Title classification
    is_cto BOOLEAN DEFAULT false,
    is_cio BOOLEAN DEFAULT false,
    is_ceo BOOLEAN DEFAULT false,
    is_cfo BOOLEAN DEFAULT false,
    is_vp_engineering BOOLEAN DEFAULT false,
    is_vp_technology BOOLEAN DEFAULT false,
    is_other_technical BOOLEAN DEFAULT false,

    -- Contact info (if found publicly)
    email VARCHAR(255),
    linkedin_url TEXT,
    twitter_url TEXT,

    -- Source
    data_source data_source NOT NULL,
    source_url TEXT,  -- Where we found this info

    -- Confidence
    confidence_score INTEGER CHECK (confidence_score >= 0 AND confidence_score <= 100),

    -- Timestamps
    discovered_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    verified_at TIMESTAMP WITH TIME ZONE,

    -- Raw data
    raw_data JSONB DEFAULT '{}'
);

CREATE INDEX idx_leadership_company ON leadership_contacts(discovered_company_id);
CREATE INDEX idx_leadership_cto ON leadership_contacts(is_cto) WHERE is_cto = true;
CREATE INDEX idx_leadership_cio ON leadership_contacts(is_cio) WHERE is_cio = true;

-- ============================================================================
-- ENRICHMENT JOBS (track enrichment progress)
-- ============================================================================

CREATE TABLE enrichment_jobs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),

    -- What to enrich
    discovered_company_id UUID REFERENCES discovered_companies(id) ON DELETE CASCADE,
    lead_id UUID REFERENCES leads(id) ON DELETE CASCADE,

    -- Job type
    job_type VARCHAR(50) NOT NULL,  -- 'website_check', 'leadership_search', 'tech_stack', etc.

    -- Status
    status discovery_status DEFAULT 'pending',
    attempts INTEGER DEFAULT 0,
    max_attempts INTEGER DEFAULT 3,

    -- Results
    result JSONB,
    error_message TEXT,

    -- Timing
    queued_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    started_at TIMESTAMP WITH TIME ZONE,
    completed_at TIMESTAMP WITH TIME ZONE,

    -- Constraint: must have either discovered_company_id or lead_id
    CONSTRAINT enrichment_target CHECK (
        (discovered_company_id IS NOT NULL) OR (lead_id IS NOT NULL)
    )
);

CREATE INDEX idx_enrichment_jobs_status ON enrichment_jobs(status);
CREATE INDEX idx_enrichment_jobs_company ON enrichment_jobs(discovered_company_id);
CREATE INDEX idx_enrichment_jobs_lead ON enrichment_jobs(lead_id);
CREATE INDEX idx_enrichment_jobs_queued ON enrichment_jobs(queued_at) WHERE status = 'pending';

-- ============================================================================
-- DATA SOURCE CONFIGS (API keys and settings for each source)
-- ============================================================================

CREATE TABLE data_source_configs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),

    source data_source NOT NULL UNIQUE,
    display_name VARCHAR(100) NOT NULL,

    -- Configuration (encrypted in production)
    config JSONB NOT NULL DEFAULT '{}',
    -- Example: {"api_key": "...", "rate_limit": 100, "enabled": true}

    -- Status
    is_enabled BOOLEAN DEFAULT false,
    last_used_at TIMESTAMP WITH TIME ZONE,
    last_error TEXT,

    -- Usage tracking
    requests_today INTEGER DEFAULT 0,
    requests_this_month INTEGER DEFAULT 0,
    daily_limit INTEGER,
    monthly_limit INTEGER,

    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Insert default source configs
INSERT INTO data_source_configs (source, display_name, config) VALUES
    ('sec_edgar', 'SEC EDGAR (Free)', '{"enabled": true, "rate_limit": 10}'),
    ('crunchbase', 'Crunchbase', '{"enabled": false, "api_key": ""}'),
    ('apollo', 'Apollo.io', '{"enabled": false, "api_key": ""}'),
    ('zoominfo', 'ZoomInfo', '{"enabled": false, "api_key": ""}'),
    ('clearbit', 'Clearbit', '{"enabled": false, "api_key": ""}'),
    ('web_enrichment', 'Website Enrichment', '{"enabled": true, "rate_limit": 5, "respect_robots": true}');

-- ============================================================================
-- HELPER FUNCTIONS
-- ============================================================================

-- Function to convert discovered company to lead
CREATE OR REPLACE FUNCTION convert_to_lead(
    p_discovered_company_id UUID,
    p_user_id UUID DEFAULT NULL
) RETURNS UUID AS $$
DECLARE
    v_lead_id UUID;
    v_company RECORD;
BEGIN
    -- Get the discovered company
    SELECT * INTO v_company FROM discovered_companies WHERE id = p_discovered_company_id;

    IF v_company IS NULL THEN
        RAISE EXCEPTION 'Discovered company not found: %', p_discovered_company_id;
    END IF;

    IF v_company.converted_to_lead_id IS NOT NULL THEN
        RAISE EXCEPTION 'Company already converted to lead: %', v_company.converted_to_lead_id;
    END IF;

    -- Check if lead already exists with this domain
    SELECT id INTO v_lead_id FROM leads
    WHERE normalized_domain = v_company.normalized_domain
    LIMIT 1;

    IF v_lead_id IS NOT NULL THEN
        -- Link to existing lead
        UPDATE discovered_companies
        SET converted_to_lead_id = v_lead_id, converted_at = NOW()
        WHERE id = p_discovered_company_id;
        RETURN v_lead_id;
    END IF;

    -- Create new lead
    INSERT INTO leads (
        company_name,
        normalized_company_name,
        domain,
        normalized_domain,
        vertical,
        sub_vertical,
        employee_count_range,
        headquarters_location,
        description,
        notes,
        source_id,
        created_by
    ) VALUES (
        v_company.company_name,
        v_company.normalized_company_name,
        v_company.domain,
        v_company.normalized_domain,
        v_company.industry,
        v_company.sub_industry,
        v_company.employee_range,
        CONCAT(v_company.headquarters_city, ', ', v_company.headquarters_state),
        v_company.description,
        CONCAT('Discovered via ', v_company.data_source, '. Rating: ', v_company.rating),
        (SELECT id FROM sources WHERE name = 'AI Discovery' LIMIT 1),
        p_user_id
    ) RETURNING id INTO v_lead_id;

    -- Update discovered company
    UPDATE discovered_companies
    SET converted_to_lead_id = v_lead_id, converted_at = NOW()
    WHERE id = p_discovered_company_id;

    RETURN v_lead_id;
END;
$$ LANGUAGE plpgsql;

-- Add AI Discovery source
INSERT INTO sources (id, name, source_type, description, created_by)
VALUES (
    '00000000-0000-0000-0000-000000000003',
    'AI Discovery',
    'api_sync',
    'Leads discovered through AI-powered company search',
    '00000000-0000-0000-0000-000000000001'
);

-- ============================================================================
-- VIEWS
-- ============================================================================

-- View for discovery search results with stats
CREATE VIEW discovery_search_summary AS
SELECT
    ds.id,
    ds.name,
    ds.parameters,
    ds.status,
    ds.last_run_at,
    ds.max_results,
    COUNT(dc.id) as total_found,
    COUNT(dc.id) FILTER (WHERE dc.rating = 'good') as good_count,
    COUNT(dc.id) FILTER (WHERE dc.rating = 'potential') as potential_count,
    COUNT(dc.id) FILTER (WHERE dc.rating = 'bad') as bad_count,
    COUNT(dc.id) FILTER (WHERE dc.rating = 'unrated') as unrated_count,
    COUNT(dc.id) FILTER (WHERE dc.converted_to_lead_id IS NOT NULL) as converted_count,
    COUNT(lc.id) as total_leadership_found,
    COUNT(lc.id) FILTER (WHERE lc.is_cto OR lc.is_cio) as cto_cio_count
FROM discovery_searches ds
LEFT JOIN discovered_companies dc ON dc.search_id = ds.id
LEFT JOIN leadership_contacts lc ON lc.discovered_company_id = dc.id
GROUP BY ds.id;

-- View for companies with leadership
CREATE VIEW companies_with_leadership AS
SELECT
    dc.*,
    COALESCE(
        json_agg(
            json_build_object(
                'id', lc.id,
                'name', lc.full_name,
                'title', lc.title,
                'is_cto', lc.is_cto,
                'is_cio', lc.is_cio,
                'linkedin_url', lc.linkedin_url,
                'email', lc.email
            )
        ) FILTER (WHERE lc.id IS NOT NULL),
        '[]'
    ) as leadership_details
FROM discovered_companies dc
LEFT JOIN leadership_contacts lc ON lc.discovered_company_id = dc.id
GROUP BY dc.id;
