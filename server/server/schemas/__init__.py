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

__all__ = [
    "LeadCreate",
    "LeadUpdate",
    "LeadSummary",
    "LeadDetail",
    "LeadList",
    "StageUpdate",
    "EnrichmentSnapshotCreate",
    "EnrichmentSnapshotResponse",
    "ScoringEventResponse",
    "ScoreReason",
    "PageContentSchema",
    "GeneratedPageResponse",
    "PageGenerateRequest",
    "TouchCreate",
    "TouchResponse",
    "PaginatedResponse",
]
