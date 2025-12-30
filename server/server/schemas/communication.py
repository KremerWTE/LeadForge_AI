"""
Communication tracking schemas.
"""
from datetime import datetime, date, time
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


# ============================================================================
# CONTACT SCHEMAS
# ============================================================================

class ContactBase(BaseModel):
    full_name: str
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    title: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    linkedin_url: Optional[str] = None
    is_primary: bool = False
    is_decision_maker: bool = False
    department: Optional[str] = None
    contact_preference: str = "any"
    best_time_to_contact: Optional[str] = None
    timezone: Optional[str] = None
    notes: Optional[str] = None


class ContactCreate(ContactBase):
    lead_id: UUID


class ContactUpdate(BaseModel):
    full_name: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    title: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    linkedin_url: Optional[str] = None
    is_primary: Optional[bool] = None
    is_decision_maker: Optional[bool] = None
    department: Optional[str] = None
    contact_preference: Optional[str] = None
    best_time_to_contact: Optional[str] = None
    timezone: Optional[str] = None
    notes: Optional[str] = None


class ContactResponse(ContactBase):
    id: UUID
    lead_id: UUID
    last_contacted_at: Optional[datetime] = None
    total_touches: int = 0
    total_responses: int = 0
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ============================================================================
# COMMUNICATION LOG SCHEMAS
# ============================================================================

class CommunicationBase(BaseModel):
    direction: str  # outbound/inbound
    channel: str  # email/call/linkedin/meeting/other
    subject: Optional[str] = None
    body: Optional[str] = None
    summary: Optional[str] = None
    occurred_at: datetime


class CommunicationCreate(CommunicationBase):
    lead_id: UUID
    contact_id: Optional[UUID] = None

    # Email fields
    email_from: Optional[str] = None
    email_to: Optional[str] = None
    email_cc: Optional[str] = None

    # Call fields
    call_duration_seconds: Optional[int] = None
    call_outcome: Optional[str] = None  # connected, voicemail, no_answer, busy

    # Meeting fields
    meeting_location: Optional[str] = None
    meeting_attendees: Optional[str] = None
    meeting_duration_minutes: Optional[int] = None

    # Response tracking
    awaiting_response: bool = False


class CommunicationUpdate(BaseModel):
    subject: Optional[str] = None
    body: Optional[str] = None
    summary: Optional[str] = None
    awaiting_response: Optional[bool] = None
    response_received: Optional[bool] = None
    response_sentiment: Optional[str] = None
    call_outcome: Optional[str] = None


class CommunicationResponse(CommunicationBase):
    id: UUID
    lead_id: UUID
    contact_id: Optional[UUID] = None

    # Email fields
    email_from: Optional[str] = None
    email_to: Optional[str] = None
    email_thread_id: Optional[str] = None

    # Call fields
    call_duration_seconds: Optional[int] = None
    call_outcome: Optional[str] = None

    # Meeting fields
    meeting_location: Optional[str] = None
    meeting_duration_minutes: Optional[int] = None

    # Response tracking
    awaiting_response: bool = False
    response_received: bool = False
    response_received_at: Optional[datetime] = None
    response_sentiment: Optional[str] = None

    # AI analysis
    ai_summary: Optional[str] = None
    ai_next_steps: Optional[str] = None

    created_at: datetime

    class Config:
        from_attributes = True


# ============================================================================
# TASK SCHEMAS
# ============================================================================

class TaskBase(BaseModel):
    title: str
    description: Optional[str] = None
    task_type: str  # follow_up, call, email, meeting, research, other
    due_date: date
    due_time: Optional[time] = None
    priority: str = "medium"


class TaskCreate(TaskBase):
    lead_id: Optional[UUID] = None
    contact_id: Optional[UUID] = None
    reminder_at: Optional[datetime] = None
    assigned_to: Optional[UUID] = None


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    task_type: Optional[str] = None
    due_date: Optional[date] = None
    due_time: Optional[time] = None
    priority: Optional[str] = None
    status: Optional[str] = None
    completion_notes: Optional[str] = None


class TaskComplete(BaseModel):
    completion_notes: Optional[str] = None
    resulting_communication_id: Optional[UUID] = None


class TaskResponse(TaskBase):
    id: UUID
    lead_id: Optional[UUID] = None
    contact_id: Optional[UUID] = None
    status: str
    reminder_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    completion_notes: Optional[str] = None
    assigned_to: Optional[UUID] = None
    created_by: Optional[UUID] = None
    created_at: datetime
    updated_at: datetime

    # Include lead info for context
    lead_company_name: Optional[str] = None

    class Config:
        from_attributes = True


# ============================================================================
# EMAIL TEMPLATE SCHEMAS
# ============================================================================

class EmailTemplateBase(BaseModel):
    name: str
    description: Optional[str] = None
    category: Optional[str] = None
    subject_template: str
    body_template: str
    available_variables: list[str] = []
    is_shared: bool = True


class EmailTemplateCreate(EmailTemplateBase):
    pass


class EmailTemplateUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    subject_template: Optional[str] = None
    body_template: Optional[str] = None
    available_variables: Optional[list[str]] = None
    is_active: Optional[bool] = None
    is_shared: Optional[bool] = None


class EmailTemplateResponse(EmailTemplateBase):
    id: UUID
    is_active: bool = True
    times_used: int = 0
    avg_response_rate: Optional[float] = None
    created_by: Optional[UUID] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class EmailTemplateRender(BaseModel):
    """Request to render a template with variables."""
    template_id: UUID
    variables: dict[str, str]


class EmailTemplateRendered(BaseModel):
    """Rendered template result."""
    subject: str
    body: str


# ============================================================================
# CADENCE SCHEMAS
# ============================================================================

class CadenceSettingsResponse(BaseModel):
    id: UUID
    stage: Optional[str] = None
    min_days_between_touches: int
    max_touches_per_week: int
    max_touches_per_month: int
    max_emails_per_week: int
    max_calls_per_week: int
    max_linkedin_per_week: int
    days_until_follow_up: int
    days_until_cold: int
    is_active: bool

    class Config:
        from_attributes = True


class CadenceCheck(BaseModel):
    """Result of checking if a lead can be contacted."""
    can_contact: bool
    reason: Optional[str] = None
    next_contact_date: Optional[date] = None
    touches_this_week: int = 0
    touches_this_month: int = 0
    days_since_last_contact: Optional[int] = None


# ============================================================================
# COMMUNICATION SUMMARY SCHEMAS
# ============================================================================

class LeadCommunicationSummaryResponse(BaseModel):
    lead_id: UUID
    total_communications: int = 0
    total_emails_sent: int = 0
    total_emails_received: int = 0
    total_calls: int = 0
    total_meetings: int = 0
    emails_awaiting_response: int = 0
    response_rate: Optional[float] = None
    first_contact_at: Optional[datetime] = None
    last_outbound_at: Optional[datetime] = None
    last_inbound_at: Optional[datetime] = None
    next_follow_up_date: Optional[date] = None
    days_since_last_contact: Optional[int] = None
    is_in_cooling_period: bool = False
    is_overdue_for_contact: bool = False
    is_going_cold: bool = False
    engagement_score: int = 0

    class Config:
        from_attributes = True


# ============================================================================
# ACTIVITY TIMELINE SCHEMAS
# ============================================================================

class ActivityItem(BaseModel):
    """Single item in the activity timeline."""
    id: UUID
    activity_type: str  # communication, stage_change, task
    sub_type: str  # email, call, meeting, etc.
    direction: Optional[str] = None
    title: str
    description: Optional[str] = None
    occurred_at: datetime
    created_by: Optional[UUID] = None


class ActivityTimeline(BaseModel):
    """Full activity timeline for a lead."""
    lead_id: UUID
    activities: list[ActivityItem]
    total_count: int


# ============================================================================
# SEQUENCE SCHEMAS
# ============================================================================

class SequenceStepBase(BaseModel):
    step_number: int
    action_type: str  # email, task, wait
    email_template_id: Optional[UUID] = None
    task_title: Optional[str] = None
    task_description: Optional[str] = None
    delay_days: int = 0
    skip_if_responded: bool = True
    skip_if_meeting_scheduled: bool = True


class SequenceBase(BaseModel):
    name: str
    description: Optional[str] = None
    target_stage: Optional[str] = None
    target_vertical: Optional[str] = None
    is_active: bool = True
    auto_enroll: bool = False


class SequenceCreate(SequenceBase):
    steps: list[SequenceStepBase] = []


class SequenceResponse(SequenceBase):
    id: UUID
    total_steps: int = 0
    total_enrolled: int = 0
    total_completed: int = 0
    avg_conversion_rate: Optional[float] = None
    created_by: Optional[UUID] = None
    created_at: datetime
    updated_at: datetime
    steps: list[SequenceStepBase] = []

    class Config:
        from_attributes = True


class SequenceEnrollmentCreate(BaseModel):
    sequence_id: UUID
    lead_id: UUID
    contact_id: Optional[UUID] = None


class SequenceEnrollmentResponse(BaseModel):
    id: UUID
    sequence_id: UUID
    lead_id: UUID
    contact_id: Optional[UUID] = None
    current_step: int
    status: str
    enrolled_at: datetime
    next_step_due_at: Optional[datetime] = None
    responded: bool = False
    meeting_scheduled: bool = False

    class Config:
        from_attributes = True
