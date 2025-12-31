"""Pydantic schemas for API request/response validation."""
from server.schemas.lead import (
    LeadCreate,
    LeadUpdate,
    LeadSummary,
    LeadDetail,
    LeadList,
    StageUpdate,
)
from server.schemas.enrichment import EnrichmentSnapshotCreate, EnrichmentSnapshotResponse
from server.schemas.scoring import ScoringEventResponse, ScoreReason
from server.schemas.page import (
    PageContentSchema,
    GeneratedPageResponse,
    PageGenerateRequest,
)
from server.schemas.outreach import TouchCreate, TouchResponse
from server.schemas.common import PaginatedResponse
from server.schemas.discovery import (
    SearchParameters,
    DiscoverySearchCreate,
    DiscoverySearchResponse,
    DiscoveredCompanyResponse,
    LeadershipContactResponse,
)
from server.schemas.communication import (
    ContactCreate,
    ContactUpdate,
    ContactResponse,
    CommunicationCreate,
    CommunicationUpdate,
    CommunicationResponse,
    TaskCreate,
    TaskUpdate,
    TaskComplete,
    TaskResponse,
    EmailTemplateCreate,
    EmailTemplateUpdate,
    EmailTemplateResponse,
    CadenceCheck,
    LeadCommunicationSummaryResponse,
    ActivityItem,
    ActivityTimeline,
)

__all__ = [
    # Lead schemas
    "LeadCreate",
    "LeadUpdate",
    "LeadSummary",
    "LeadDetail",
    "LeadList",
    "StageUpdate",
    # Enrichment schemas
    "EnrichmentSnapshotCreate",
    "EnrichmentSnapshotResponse",
    # Scoring schemas
    "ScoringEventResponse",
    "ScoreReason",
    # Page schemas
    "PageContentSchema",
    "GeneratedPageResponse",
    "PageGenerateRequest",
    # Outreach schemas
    "TouchCreate",
    "TouchResponse",
    # Common schemas
    "PaginatedResponse",
    # Discovery schemas
    "SearchParameters",
    "DiscoverySearchCreate",
    "DiscoverySearchResponse",
    "DiscoveredCompanyResponse",
    "LeadershipContactResponse",
    # Communication schemas
    "ContactCreate",
    "ContactUpdate",
    "ContactResponse",
    "CommunicationCreate",
    "CommunicationUpdate",
    "CommunicationResponse",
    "TaskCreate",
    "TaskUpdate",
    "TaskComplete",
    "TaskResponse",
    "EmailTemplateCreate",
    "EmailTemplateUpdate",
    "EmailTemplateResponse",
    "CadenceCheck",
    "LeadCommunicationSummaryResponse",
    "ActivityItem",
    "ActivityTimeline",
]
