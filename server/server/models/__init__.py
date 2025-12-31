"""SQLAlchemy models for LeadForge."""
from server.models.user import User
from server.models.source import Source
from server.models.lead import Lead
from server.models.enrichment import EnrichmentSnapshot
from server.models.scoring import ScoringEvent
from server.models.page import GeneratedPage, PageRender
from server.models.outreach import OutreachTouch
from server.models.pipeline import PipelineHistory
from server.models.audit import AuditLog
from server.models.discovery import (
    DiscoverySearch, DiscoveredCompany, LeadershipContact,
    EnrichmentJob, DiscoveryStatus, LeadRating, DataSource
)
from server.models.communication import (
    Contact, CommunicationLog, Task, CadenceSettings,
    EmailTemplate, Sequence, SequenceStep, SequenceEnrollment,
    LeadCommunicationSummary, TaskStatus, TaskPriority,
    CommunicationDirection, ContactPreference, TouchType
)

__all__ = [
    # Core models
    "User",
    "Source",
    "Lead",
    "EnrichmentSnapshot",
    "ScoringEvent",
    "GeneratedPage",
    "PageRender",
    "OutreachTouch",
    "PipelineHistory",
    "AuditLog",
    # Discovery models
    "DiscoverySearch",
    "DiscoveredCompany",
    "LeadershipContact",
    "EnrichmentJob",
    "DiscoveryStatus",
    "LeadRating",
    "DataSource",
    # Communication models
    "Contact",
    "CommunicationLog",
    "Task",
    "CadenceSettings",
    "EmailTemplate",
    "Sequence",
    "SequenceStep",
    "SequenceEnrollment",
    "LeadCommunicationSummary",
    "TaskStatus",
    "TaskPriority",
    "CommunicationDirection",
    "ContactPreference",
    "TouchType",
]
