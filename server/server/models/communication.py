"""
Communication tracking models.
"""
import enum
from datetime import datetime, date, time
from typing import Optional
from uuid import UUID

from sqlalchemy import (
    Column, String, Text, Integer, Boolean, Date, Time,
    ForeignKey, Enum, DECIMAL, ARRAY, TIMESTAMP
)
from sqlalchemy.dialects.postgresql import UUID as PGUUID, JSONB
from sqlalchemy.orm import relationship

from server.models.base import Base, TimestampMixin


class TaskStatus(str, enum.Enum):
    PENDING = "pending"
    COMPLETED = "completed"
    SKIPPED = "skipped"
    OVERDUE = "overdue"


class TaskPriority(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class CommunicationDirection(str, enum.Enum):
    OUTBOUND = "outbound"
    INBOUND = "inbound"


class ContactPreference(str, enum.Enum):
    EMAIL = "email"
    PHONE = "phone"
    LINKEDIN = "linkedin"
    ANY = "any"
    DO_NOT_CONTACT = "do_not_contact"


class TouchType(str, enum.Enum):
    EMAIL = "email"
    CALL = "call"
    LINKEDIN = "linkedin"
    MEETING = "meeting"
    OTHER = "other"


class Contact(Base, TimestampMixin):
    """Contact associated with a lead."""
    __tablename__ = "contacts"

    id = Column(PGUUID(as_uuid=True), primary_key=True, server_default="uuid_generate_v4()")
    lead_id = Column(PGUUID(as_uuid=True), ForeignKey("leads.id", ondelete="CASCADE"), nullable=False)

    # Contact info
    full_name = Column(String(255), nullable=False)
    first_name = Column(String(100))
    last_name = Column(String(100))
    title = Column(String(255))
    email = Column(String(255))
    phone = Column(String(50))
    linkedin_url = Column(String(500))

    # Role/relationship
    is_primary = Column(Boolean, default=False)
    is_decision_maker = Column(Boolean, default=False)
    department = Column(String(100))

    # Communication preferences
    contact_preference = Column(String(50), default=ContactPreference.ANY.value)
    best_time_to_contact = Column(String(100))
    timezone = Column(String(50))

    # Engagement tracking
    last_contacted_at = Column(TIMESTAMP(timezone=True))
    total_touches = Column(Integer, default=0)
    total_responses = Column(Integer, default=0)

    # Notes
    notes = Column(Text)

    # Relationships
    lead = relationship("Lead", back_populates="contacts")
    communications = relationship("CommunicationLog", back_populates="contact")
    tasks = relationship("Task", back_populates="contact")


class CommunicationLog(Base, TimestampMixin):
    """Log of all communications with leads."""
    __tablename__ = "communication_log"

    id = Column(PGUUID(as_uuid=True), primary_key=True, server_default="uuid_generate_v4()")
    lead_id = Column(PGUUID(as_uuid=True), ForeignKey("leads.id", ondelete="CASCADE"), nullable=False)
    contact_id = Column(PGUUID(as_uuid=True), ForeignKey("contacts.id", ondelete="SET NULL"))

    # Communication details
    direction = Column(String(20), nullable=False)  # outbound/inbound
    channel = Column(String(20), nullable=False)  # email/call/linkedin/meeting/other

    # Content
    subject = Column(String(500))
    body = Column(Text)
    summary = Column(Text)

    # For emails
    email_from = Column(String(255))
    email_to = Column(String(255))
    email_cc = Column(Text)
    email_message_id = Column(String(255))
    email_thread_id = Column(String(255))

    # For calls
    call_duration_seconds = Column(Integer)
    call_outcome = Column(String(100))  # connected, voicemail, no_answer, busy

    # For meetings
    meeting_location = Column(String(500))
    meeting_attendees = Column(Text)
    meeting_duration_minutes = Column(Integer)

    # Response tracking
    awaiting_response = Column(Boolean, default=False)
    response_received = Column(Boolean, default=False)
    response_received_at = Column(TIMESTAMP(timezone=True))
    response_sentiment = Column(String(20))  # positive, neutral, negative, interested, not_interested

    # Attachments
    attachments = Column(JSONB, default=list)

    # AI analysis
    ai_summary = Column(Text)
    ai_sentiment = Column(String(20))
    ai_next_steps = Column(Text)

    # Tracking
    created_by = Column(PGUUID(as_uuid=True), ForeignKey("users.id"))
    occurred_at = Column(TIMESTAMP(timezone=True), nullable=False)

    # Relationships
    lead = relationship("Lead", back_populates="communications")
    contact = relationship("Contact", back_populates="communications")


class Task(Base, TimestampMixin):
    """Tasks and reminders for lead follow-up."""
    __tablename__ = "tasks"

    id = Column(PGUUID(as_uuid=True), primary_key=True, server_default="uuid_generate_v4()")
    lead_id = Column(PGUUID(as_uuid=True), ForeignKey("leads.id", ondelete="CASCADE"))
    contact_id = Column(PGUUID(as_uuid=True), ForeignKey("contacts.id", ondelete="SET NULL"))

    # Task details
    title = Column(String(500), nullable=False)
    description = Column(Text)
    task_type = Column(String(50), nullable=False)  # follow_up, call, email, meeting, research, other

    # Scheduling
    due_date = Column(Date, nullable=False)
    due_time = Column(Time)
    reminder_at = Column(TIMESTAMP(timezone=True))

    # Priority & Status
    priority = Column(String(20), default=TaskPriority.MEDIUM.value)
    status = Column(String(20), default=TaskStatus.PENDING.value)

    # Completion
    completed_at = Column(TIMESTAMP(timezone=True))
    completed_by = Column(PGUUID(as_uuid=True), ForeignKey("users.id"))
    completion_notes = Column(Text)

    # If this task resulted in a communication
    resulting_communication_id = Column(PGUUID(as_uuid=True), ForeignKey("communication_log.id"))

    # Assignment
    assigned_to = Column(PGUUID(as_uuid=True), ForeignKey("users.id"))
    created_by = Column(PGUUID(as_uuid=True), ForeignKey("users.id"))

    # Relationships
    lead = relationship("Lead", back_populates="tasks")
    contact = relationship("Contact", back_populates="tasks")


class CadenceSettings(Base, TimestampMixin):
    """Settings for communication cadence to prevent over-contacting."""
    __tablename__ = "cadence_settings"

    id = Column(PGUUID(as_uuid=True), primary_key=True, server_default="uuid_generate_v4()")

    # Scope (global or per-stage)
    stage = Column(String(20))  # NULL means global default

    # Cooling periods
    min_days_between_touches = Column(Integer, default=5)
    max_touches_per_week = Column(Integer, default=2)
    max_touches_per_month = Column(Integer, default=6)

    # Channel-specific limits
    max_emails_per_week = Column(Integer, default=2)
    max_calls_per_week = Column(Integer, default=1)
    max_linkedin_per_week = Column(Integer, default=1)

    # Escalation
    days_until_follow_up = Column(Integer, default=7)
    days_until_cold = Column(Integer, default=30)

    # Active flag
    is_active = Column(Boolean, default=True)


class LeadCommunicationSummary(Base):
    """Denormalized summary of lead communications for quick access."""
    __tablename__ = "lead_communication_summary"

    lead_id = Column(PGUUID(as_uuid=True), ForeignKey("leads.id", ondelete="CASCADE"), primary_key=True)

    # Counts
    total_communications = Column(Integer, default=0)
    total_emails_sent = Column(Integer, default=0)
    total_emails_received = Column(Integer, default=0)
    total_calls = Column(Integer, default=0)
    total_meetings = Column(Integer, default=0)

    # Response rates
    emails_awaiting_response = Column(Integer, default=0)
    response_rate = Column(DECIMAL(5, 2))
    avg_response_time_hours = Column(DECIMAL(10, 2))

    # Timing
    first_contact_at = Column(TIMESTAMP(timezone=True))
    last_outbound_at = Column(TIMESTAMP(timezone=True))
    last_inbound_at = Column(TIMESTAMP(timezone=True))
    next_follow_up_date = Column(Date)

    # Cadence status
    days_since_last_contact = Column(Integer)
    is_in_cooling_period = Column(Boolean, default=False)
    cooling_period_ends_at = Column(Date)
    touches_this_week = Column(Integer, default=0)
    touches_this_month = Column(Integer, default=0)

    # Health indicators
    is_overdue_for_contact = Column(Boolean, default=False)
    is_going_cold = Column(Boolean, default=False)
    engagement_score = Column(Integer, default=0)

    # Timestamps
    updated_at = Column(TIMESTAMP(timezone=True), server_default="NOW()")


class EmailTemplate(Base, TimestampMixin):
    """Email templates for outreach."""
    __tablename__ = "email_templates"

    id = Column(PGUUID(as_uuid=True), primary_key=True, server_default="uuid_generate_v4()")

    # Template info
    name = Column(String(255), nullable=False)
    description = Column(Text)
    category = Column(String(100))  # initial_outreach, follow_up, proposal, etc.

    # Content
    subject_template = Column(String(500), nullable=False)
    body_template = Column(Text, nullable=False)

    # Variables available
    available_variables = Column(ARRAY(String), default=list)

    # Usage tracking
    times_used = Column(Integer, default=0)
    avg_response_rate = Column(DECIMAL(5, 2))

    # Status
    is_active = Column(Boolean, default=True)

    # Ownership
    created_by = Column(PGUUID(as_uuid=True), ForeignKey("users.id"))
    is_shared = Column(Boolean, default=True)


class Sequence(Base, TimestampMixin):
    """Automated follow-up sequences."""
    __tablename__ = "sequences"

    id = Column(PGUUID(as_uuid=True), primary_key=True, server_default="uuid_generate_v4()")

    # Sequence info
    name = Column(String(255), nullable=False)
    description = Column(Text)

    # Target
    target_stage = Column(String(20))
    target_vertical = Column(String(100))

    # Settings
    is_active = Column(Boolean, default=True)
    auto_enroll = Column(Boolean, default=False)

    # Stats
    total_steps = Column(Integer, default=0)
    total_enrolled = Column(Integer, default=0)
    total_completed = Column(Integer, default=0)
    avg_conversion_rate = Column(DECIMAL(5, 2))

    # Ownership
    created_by = Column(PGUUID(as_uuid=True), ForeignKey("users.id"))

    # Relationships
    steps = relationship("SequenceStep", back_populates="sequence", order_by="SequenceStep.step_number")
    enrollments = relationship("SequenceEnrollment", back_populates="sequence")


class SequenceStep(Base):
    """Steps in a sequence."""
    __tablename__ = "sequence_steps"

    id = Column(PGUUID(as_uuid=True), primary_key=True, server_default="uuid_generate_v4()")
    sequence_id = Column(PGUUID(as_uuid=True), ForeignKey("sequences.id", ondelete="CASCADE"), nullable=False)

    # Step order
    step_number = Column(Integer, nullable=False)

    # Action
    action_type = Column(String(50), nullable=False)  # email, task, wait

    # For email steps
    email_template_id = Column(PGUUID(as_uuid=True), ForeignKey("email_templates.id"))

    # For task steps
    task_title = Column(String(500))
    task_description = Column(Text)

    # Timing
    delay_days = Column(Integer, nullable=False, default=0)

    # Conditions
    skip_if_responded = Column(Boolean, default=True)
    skip_if_meeting_scheduled = Column(Boolean, default=True)

    # Timestamps
    created_at = Column(TIMESTAMP(timezone=True), server_default="NOW()")

    # Relationships
    sequence = relationship("Sequence", back_populates="steps")
    email_template = relationship("EmailTemplate")


class SequenceEnrollment(Base):
    """Lead enrollments in sequences."""
    __tablename__ = "sequence_enrollments"

    id = Column(PGUUID(as_uuid=True), primary_key=True, server_default="uuid_generate_v4()")
    sequence_id = Column(PGUUID(as_uuid=True), ForeignKey("sequences.id", ondelete="CASCADE"), nullable=False)
    lead_id = Column(PGUUID(as_uuid=True), ForeignKey("leads.id", ondelete="CASCADE"), nullable=False)
    contact_id = Column(PGUUID(as_uuid=True), ForeignKey("contacts.id"))

    # Progress
    current_step = Column(Integer, default=1)
    status = Column(String(50), default="active")  # active, paused, completed, unsubscribed

    # Tracking
    enrolled_at = Column(TIMESTAMP(timezone=True), server_default="NOW()")
    last_step_completed_at = Column(TIMESTAMP(timezone=True))
    next_step_due_at = Column(TIMESTAMP(timezone=True))
    completed_at = Column(TIMESTAMP(timezone=True))

    # Results
    responded = Column(Boolean, default=False)
    responded_at = Column(TIMESTAMP(timezone=True))
    meeting_scheduled = Column(Boolean, default=False)

    # Relationships
    sequence = relationship("Sequence", back_populates="enrollments")
    lead = relationship("Lead")
    contact = relationship("Contact")
