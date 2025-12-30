-- LeadForge Communication Tracking
-- Version: 1.0.0
-- Description: Comprehensive lead communication tracking with cadence management

-- ============================================================================
-- ENUM TYPES
-- ============================================================================

CREATE TYPE task_status AS ENUM (
    'pending',
    'completed',
    'skipped',
    'overdue'
);

CREATE TYPE task_priority AS ENUM (
    'low',
    'medium',
    'high',
    'urgent'
);

CREATE TYPE communication_direction AS ENUM (
    'outbound',
    'inbound'
);

CREATE TYPE contact_preference AS ENUM (
    'email',
    'phone',
    'linkedin',
    'any',
    'do_not_contact'
);

-- ============================================================================
-- CONTACTS TABLE (multiple contacts per lead)
-- ============================================================================

CREATE TABLE contacts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    lead_id UUID NOT NULL REFERENCES leads(id) ON DELETE CASCADE,

    -- Contact info
    full_name VARCHAR(255) NOT NULL,
    first_name VARCHAR(100),
    last_name VARCHAR(100),
    title VARCHAR(255),
    email VARCHAR(255),
    phone VARCHAR(50),
    linkedin_url VARCHAR(500),

    -- Role/relationship
    is_primary BOOLEAN DEFAULT false,
    is_decision_maker BOOLEAN DEFAULT false,
    department VARCHAR(100),

    -- Communication preferences
    contact_preference contact_preference DEFAULT 'any',
    best_time_to_contact VARCHAR(100),  -- e.g., "Morning", "After 2pm"
    timezone VARCHAR(50),

    -- Engagement tracking
    last_contacted_at TIMESTAMP WITH TIME ZONE,
    total_touches INTEGER DEFAULT 0,
    total_responses INTEGER DEFAULT 0,

    -- Notes
    notes TEXT,

    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_contacts_lead ON contacts(lead_id);
CREATE INDEX idx_contacts_email ON contacts(email);
CREATE INDEX idx_contacts_primary ON contacts(lead_id, is_primary) WHERE is_primary = true;

-- ============================================================================
-- COMMUNICATION LOG (detailed tracking of all communications)
-- ============================================================================

CREATE TABLE communication_log (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    lead_id UUID NOT NULL REFERENCES leads(id) ON DELETE CASCADE,
    contact_id UUID REFERENCES contacts(id) ON DELETE SET NULL,

    -- Communication details
    direction communication_direction NOT NULL,
    channel touch_type NOT NULL,  -- Reuse: email, call, linkedin, meeting, other

    -- Content
    subject VARCHAR(500),
    body TEXT,
    summary TEXT,  -- Brief summary for timeline view

    -- For emails
    email_from VARCHAR(255),
    email_to VARCHAR(255),
    email_cc TEXT,
    email_message_id VARCHAR(255),  -- For threading
    email_thread_id VARCHAR(255),

    -- For calls
    call_duration_seconds INTEGER,
    call_outcome VARCHAR(100),  -- connected, voicemail, no_answer, busy

    -- For meetings
    meeting_location VARCHAR(500),
    meeting_attendees TEXT,
    meeting_duration_minutes INTEGER,

    -- Response tracking
    awaiting_response BOOLEAN DEFAULT false,
    response_received BOOLEAN DEFAULT false,
    response_received_at TIMESTAMP WITH TIME ZONE,
    response_sentiment VARCHAR(20),  -- positive, neutral, negative, interested, not_interested

    -- Attachments
    attachments JSONB DEFAULT '[]',  -- [{name, url, size}]

    -- AI analysis (optional)
    ai_summary TEXT,
    ai_sentiment VARCHAR(20),
    ai_next_steps TEXT,

    -- Tracking
    created_by UUID REFERENCES users(id),
    occurred_at TIMESTAMP WITH TIME ZONE NOT NULL,

    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_comms_lead ON communication_log(lead_id);
CREATE INDEX idx_comms_contact ON communication_log(contact_id);
CREATE INDEX idx_comms_occurred ON communication_log(occurred_at DESC);
CREATE INDEX idx_comms_channel ON communication_log(channel);
CREATE INDEX idx_comms_direction ON communication_log(direction);
CREATE INDEX idx_comms_awaiting ON communication_log(awaiting_response) WHERE awaiting_response = true;
CREATE INDEX idx_comms_thread ON communication_log(email_thread_id) WHERE email_thread_id IS NOT NULL;

-- ============================================================================
-- TASKS/REMINDERS (follow-up tracking)
-- ============================================================================

CREATE TABLE tasks (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    lead_id UUID REFERENCES leads(id) ON DELETE CASCADE,
    contact_id UUID REFERENCES contacts(id) ON DELETE SET NULL,

    -- Task details
    title VARCHAR(500) NOT NULL,
    description TEXT,
    task_type VARCHAR(50) NOT NULL,  -- follow_up, call, email, meeting, research, other

    -- Scheduling
    due_date DATE NOT NULL,
    due_time TIME,
    reminder_at TIMESTAMP WITH TIME ZONE,

    -- Priority & Status
    priority task_priority DEFAULT 'medium',
    status task_status DEFAULT 'pending',

    -- Completion
    completed_at TIMESTAMP WITH TIME ZONE,
    completed_by UUID REFERENCES users(id),
    completion_notes TEXT,

    -- If this task resulted in a communication
    resulting_communication_id UUID REFERENCES communication_log(id),

    -- Assignment
    assigned_to UUID REFERENCES users(id),
    created_by UUID REFERENCES users(id),

    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_tasks_lead ON tasks(lead_id);
CREATE INDEX idx_tasks_assigned ON tasks(assigned_to);
CREATE INDEX idx_tasks_due ON tasks(due_date);
CREATE INDEX idx_tasks_status ON tasks(status);
CREATE INDEX idx_tasks_pending_due ON tasks(due_date, priority) WHERE status = 'pending';
CREATE INDEX idx_tasks_overdue ON tasks(due_date) WHERE status = 'pending' AND due_date < CURRENT_DATE;

-- ============================================================================
-- CADENCE SETTINGS (prevent over-contacting)
-- ============================================================================

CREATE TABLE cadence_settings (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),

    -- Scope (global or per-stage)
    stage lead_stage,  -- NULL means global default

    -- Cooling periods (minimum days between contacts)
    min_days_between_touches INTEGER DEFAULT 5,
    max_touches_per_week INTEGER DEFAULT 2,
    max_touches_per_month INTEGER DEFAULT 6,

    -- Channel-specific limits
    max_emails_per_week INTEGER DEFAULT 2,
    max_calls_per_week INTEGER DEFAULT 1,
    max_linkedin_per_week INTEGER DEFAULT 1,

    -- Escalation
    days_until_follow_up INTEGER DEFAULT 7,  -- Default follow-up reminder
    days_until_cold INTEGER DEFAULT 30,  -- When to mark as cold/needs attention

    -- Active flag
    is_active BOOLEAN DEFAULT true,

    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    -- Only one setting per stage (or one global)
    CONSTRAINT unique_stage_cadence UNIQUE (stage)
);

-- Insert default cadence settings
INSERT INTO cadence_settings (stage, min_days_between_touches, max_touches_per_week, days_until_follow_up)
VALUES
    (NULL, 5, 2, 7),  -- Global default
    ('new', 3, 3, 5),  -- New leads: can contact more frequently
    ('contacted', 5, 2, 7),
    ('qualified', 4, 2, 5),
    ('proposal', 3, 3, 3),  -- Proposal stage: more frequent follow-up
    ('negotiation', 2, 4, 2);  -- Negotiation: stay close

-- ============================================================================
-- LEAD COMMUNICATION SUMMARY (denormalized for quick access)
-- ============================================================================

CREATE TABLE lead_communication_summary (
    lead_id UUID PRIMARY KEY REFERENCES leads(id) ON DELETE CASCADE,

    -- Counts
    total_communications INTEGER DEFAULT 0,
    total_emails_sent INTEGER DEFAULT 0,
    total_emails_received INTEGER DEFAULT 0,
    total_calls INTEGER DEFAULT 0,
    total_meetings INTEGER DEFAULT 0,

    -- Response rates
    emails_awaiting_response INTEGER DEFAULT 0,
    response_rate DECIMAL(5,2),  -- percentage
    avg_response_time_hours DECIMAL(10,2),

    -- Timing
    first_contact_at TIMESTAMP WITH TIME ZONE,
    last_outbound_at TIMESTAMP WITH TIME ZONE,
    last_inbound_at TIMESTAMP WITH TIME ZONE,
    next_follow_up_date DATE,

    -- Cadence status
    days_since_last_contact INTEGER,
    is_in_cooling_period BOOLEAN DEFAULT false,
    cooling_period_ends_at DATE,
    touches_this_week INTEGER DEFAULT 0,
    touches_this_month INTEGER DEFAULT 0,

    -- Health indicators
    is_overdue_for_contact BOOLEAN DEFAULT false,
    is_going_cold BOOLEAN DEFAULT false,
    engagement_score INTEGER DEFAULT 0,  -- 0-100 based on responsiveness

    -- Timestamps
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- ============================================================================
-- EMAIL TEMPLATES
-- ============================================================================

CREATE TABLE email_templates (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),

    -- Template info
    name VARCHAR(255) NOT NULL,
    description TEXT,
    category VARCHAR(100),  -- initial_outreach, follow_up, proposal, etc.

    -- Content
    subject_template VARCHAR(500) NOT NULL,
    body_template TEXT NOT NULL,

    -- Variables available: {{company_name}}, {{contact_name}}, {{vertical}}, etc.
    available_variables TEXT[] DEFAULT '{}',

    -- Usage tracking
    times_used INTEGER DEFAULT 0,
    avg_response_rate DECIMAL(5,2),

    -- Status
    is_active BOOLEAN DEFAULT true,

    -- Ownership
    created_by UUID REFERENCES users(id),
    is_shared BOOLEAN DEFAULT true,

    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_templates_category ON email_templates(category);
CREATE INDEX idx_templates_active ON email_templates(is_active) WHERE is_active = true;

-- ============================================================================
-- SEQUENCES (automated follow-up sequences)
-- ============================================================================

CREATE TABLE sequences (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),

    -- Sequence info
    name VARCHAR(255) NOT NULL,
    description TEXT,

    -- Target
    target_stage lead_stage,  -- Which stage this applies to
    target_vertical VARCHAR(100),  -- Optional vertical filter

    -- Settings
    is_active BOOLEAN DEFAULT true,
    auto_enroll BOOLEAN DEFAULT false,  -- Auto-enroll matching leads

    -- Steps defined in sequence_steps table
    total_steps INTEGER DEFAULT 0,

    -- Tracking
    total_enrolled INTEGER DEFAULT 0,
    total_completed INTEGER DEFAULT 0,
    avg_conversion_rate DECIMAL(5,2),

    -- Ownership
    created_by UUID REFERENCES users(id),

    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE sequence_steps (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    sequence_id UUID NOT NULL REFERENCES sequences(id) ON DELETE CASCADE,

    -- Step order
    step_number INTEGER NOT NULL,

    -- Action
    action_type VARCHAR(50) NOT NULL,  -- email, task, wait

    -- For email steps
    email_template_id UUID REFERENCES email_templates(id),

    -- For task steps
    task_title VARCHAR(500),
    task_description TEXT,

    -- Timing
    delay_days INTEGER NOT NULL DEFAULT 0,  -- Days after previous step

    -- Conditions
    skip_if_responded BOOLEAN DEFAULT true,
    skip_if_meeting_scheduled BOOLEAN DEFAULT true,

    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    CONSTRAINT unique_sequence_step UNIQUE (sequence_id, step_number)
);

CREATE TABLE sequence_enrollments (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    sequence_id UUID NOT NULL REFERENCES sequences(id) ON DELETE CASCADE,
    lead_id UUID NOT NULL REFERENCES leads(id) ON DELETE CASCADE,
    contact_id UUID REFERENCES contacts(id),

    -- Progress
    current_step INTEGER DEFAULT 1,
    status VARCHAR(50) DEFAULT 'active',  -- active, paused, completed, unsubscribed

    -- Tracking
    enrolled_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    last_step_completed_at TIMESTAMP WITH TIME ZONE,
    next_step_due_at TIMESTAMP WITH TIME ZONE,
    completed_at TIMESTAMP WITH TIME ZONE,

    -- Results
    responded BOOLEAN DEFAULT false,
    responded_at TIMESTAMP WITH TIME ZONE,
    meeting_scheduled BOOLEAN DEFAULT false,

    CONSTRAINT unique_lead_sequence UNIQUE (sequence_id, lead_id)
);

CREATE INDEX idx_enrollments_sequence ON sequence_enrollments(sequence_id);
CREATE INDEX idx_enrollments_lead ON sequence_enrollments(lead_id);
CREATE INDEX idx_enrollments_active ON sequence_enrollments(status, next_step_due_at) WHERE status = 'active';

-- ============================================================================
-- ACTIVITY TIMELINE VIEW
-- ============================================================================

CREATE OR REPLACE VIEW lead_activity_timeline AS
SELECT
    lead_id,
    occurred_at as activity_at,
    'communication' as activity_type,
    channel::text as sub_type,
    direction::text as direction,
    subject as title,
    summary as description,
    created_by,
    id as reference_id
FROM communication_log

UNION ALL

SELECT
    lead_id,
    changed_at as activity_at,
    'stage_change' as activity_type,
    to_stage::text as sub_type,
    NULL as direction,
    'Stage changed to ' || to_stage::text as title,
    reason as description,
    changed_by as created_by,
    id as reference_id
FROM pipeline_history

UNION ALL

SELECT
    lead_id,
    COALESCE(completed_at, created_at) as activity_at,
    'task' as activity_type,
    task_type as sub_type,
    NULL as direction,
    title,
    description,
    created_by,
    id as reference_id
FROM tasks

ORDER BY activity_at DESC;

-- ============================================================================
-- HELPER FUNCTIONS
-- ============================================================================

-- Function to check if lead is in cooling period
CREATE OR REPLACE FUNCTION is_lead_in_cooling_period(p_lead_id UUID)
RETURNS BOOLEAN AS $$
DECLARE
    last_touch TIMESTAMP WITH TIME ZONE;
    min_days INTEGER;
    lead_stage lead_stage;
BEGIN
    -- Get lead's current stage
    SELECT stage INTO lead_stage FROM leads WHERE id = p_lead_id;

    -- Get last outbound communication
    SELECT MAX(occurred_at) INTO last_touch
    FROM communication_log
    WHERE lead_id = p_lead_id AND direction = 'outbound';

    IF last_touch IS NULL THEN
        RETURN false;
    END IF;

    -- Get min days between touches for this stage
    SELECT COALESCE(
        (SELECT min_days_between_touches FROM cadence_settings WHERE stage = lead_stage),
        (SELECT min_days_between_touches FROM cadence_settings WHERE stage IS NULL),
        5
    ) INTO min_days;

    RETURN (NOW() - last_touch) < (min_days || ' days')::INTERVAL;
END;
$$ LANGUAGE plpgsql;

-- Function to get recommended next contact date
CREATE OR REPLACE FUNCTION get_next_contact_date(p_lead_id UUID)
RETURNS DATE AS $$
DECLARE
    last_touch TIMESTAMP WITH TIME ZONE;
    min_days INTEGER;
    lead_stage lead_stage;
BEGIN
    SELECT stage INTO lead_stage FROM leads WHERE id = p_lead_id;

    SELECT MAX(occurred_at) INTO last_touch
    FROM communication_log
    WHERE lead_id = p_lead_id AND direction = 'outbound';

    IF last_touch IS NULL THEN
        RETURN CURRENT_DATE;
    END IF;

    SELECT COALESCE(
        (SELECT min_days_between_touches FROM cadence_settings WHERE stage = lead_stage),
        (SELECT min_days_between_touches FROM cadence_settings WHERE stage IS NULL),
        5
    ) INTO min_days;

    RETURN (last_touch + (min_days || ' days')::INTERVAL)::DATE;
END;
$$ LANGUAGE plpgsql;

-- Function to update communication summary (call after each communication)
CREATE OR REPLACE FUNCTION update_communication_summary()
RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO lead_communication_summary (lead_id)
    VALUES (NEW.lead_id)
    ON CONFLICT (lead_id) DO NOTHING;

    UPDATE lead_communication_summary SET
        total_communications = (
            SELECT COUNT(*) FROM communication_log WHERE lead_id = NEW.lead_id
        ),
        total_emails_sent = (
            SELECT COUNT(*) FROM communication_log
            WHERE lead_id = NEW.lead_id AND channel = 'email' AND direction = 'outbound'
        ),
        total_emails_received = (
            SELECT COUNT(*) FROM communication_log
            WHERE lead_id = NEW.lead_id AND channel = 'email' AND direction = 'inbound'
        ),
        total_calls = (
            SELECT COUNT(*) FROM communication_log
            WHERE lead_id = NEW.lead_id AND channel = 'call'
        ),
        total_meetings = (
            SELECT COUNT(*) FROM communication_log
            WHERE lead_id = NEW.lead_id AND channel = 'meeting'
        ),
        last_outbound_at = (
            SELECT MAX(occurred_at) FROM communication_log
            WHERE lead_id = NEW.lead_id AND direction = 'outbound'
        ),
        last_inbound_at = (
            SELECT MAX(occurred_at) FROM communication_log
            WHERE lead_id = NEW.lead_id AND direction = 'inbound'
        ),
        first_contact_at = (
            SELECT MIN(occurred_at) FROM communication_log WHERE lead_id = NEW.lead_id
        ),
        days_since_last_contact = EXTRACT(DAY FROM NOW() - (
            SELECT MAX(occurred_at) FROM communication_log WHERE lead_id = NEW.lead_id
        )),
        is_in_cooling_period = is_lead_in_cooling_period(NEW.lead_id),
        next_follow_up_date = get_next_contact_date(NEW.lead_id),
        updated_at = NOW()
    WHERE lead_id = NEW.lead_id;

    -- Also update the lead's last_touch_at
    UPDATE leads SET last_touch_at = NEW.occurred_at
    WHERE id = NEW.lead_id AND (last_touch_at IS NULL OR last_touch_at < NEW.occurred_at);

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER communication_log_summary_trigger
    AFTER INSERT ON communication_log
    FOR EACH ROW
    EXECUTE FUNCTION update_communication_summary();

-- Function to update contact stats
CREATE OR REPLACE FUNCTION update_contact_stats()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.contact_id IS NOT NULL THEN
        UPDATE contacts SET
            last_contacted_at = NEW.occurred_at,
            total_touches = total_touches + 1,
            total_responses = total_responses + CASE WHEN NEW.direction = 'inbound' THEN 1 ELSE 0 END,
            updated_at = NOW()
        WHERE id = NEW.contact_id;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER communication_contact_stats_trigger
    AFTER INSERT ON communication_log
    FOR EACH ROW
    EXECUTE FUNCTION update_contact_stats();

-- ============================================================================
-- INSERT DEFAULT EMAIL TEMPLATES
-- ============================================================================

INSERT INTO email_templates (name, description, category, subject_template, body_template, available_variables)
VALUES
(
    'Initial Outreach',
    'First contact with a new lead',
    'initial_outreach',
    'Quick question about {{company_name}}''s digital presence',
    'Hi {{contact_name}},

I came across {{company_name}} and noticed a few opportunities that might help strengthen your online presence.

I''ve put together some specific observations for {{company_name}} - would you be open to a brief 15-minute call to discuss?

No pressure either way, just thought it might be valuable.

Best,
{{sender_name}}',
    ARRAY['company_name', 'contact_name', 'sender_name', 'vertical']
),
(
    'Follow Up - No Response',
    'Follow up when no response to initial outreach',
    'follow_up',
    'Following up: {{company_name}}',
    'Hi {{contact_name}},

Just wanted to follow up on my previous note. I know things get busy.

If now isn''t the right time, no worries at all. Just let me know and I''ll reach back out in a few months.

Best,
{{sender_name}}',
    ARRAY['company_name', 'contact_name', 'sender_name']
),
(
    'Value-Add Follow Up',
    'Share something valuable instead of just asking',
    'follow_up',
    'Thought you might find this useful, {{contact_name}}',
    'Hi {{contact_name}},

I came across something relevant to {{vertical}} companies like {{company_name}} and thought of you.

[Share relevant insight, article, or observation]

Hope it''s helpful - happy to discuss if you have any questions.

Best,
{{sender_name}}',
    ARRAY['company_name', 'contact_name', 'sender_name', 'vertical']
),
(
    'Meeting Request',
    'Request a meeting after showing interest',
    'meeting',
    'Let''s find a time to connect',
    'Hi {{contact_name}},

Thanks for your interest! I''d love to learn more about {{company_name}}''s goals and share some ideas.

Would any of these times work for a quick call?
- [Time option 1]
- [Time option 2]
- [Time option 3]

Or feel free to grab a time that works: [calendar link]

Looking forward to it!

Best,
{{sender_name}}',
    ARRAY['company_name', 'contact_name', 'sender_name']
),
(
    'Post-Meeting Follow Up',
    'Follow up after a meeting',
    'post_meeting',
    'Great connecting, {{contact_name}}!',
    'Hi {{contact_name}},

Thanks for taking the time to chat today. It was great learning more about {{company_name}}.

As discussed:
- [Key point 1]
- [Key point 2]
- [Next steps]

Let me know if you have any questions in the meantime.

Best,
{{sender_name}}',
    ARRAY['company_name', 'contact_name', 'sender_name']
);
