"""Enrichment schemas."""
from datetime import datetime, date
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class EnrichmentSnapshotCreate(BaseModel):
    """Schema for creating an enrichment snapshot."""
    # Website analysis
    has_website: Optional[bool] = None
    domain_parked: bool = False
    lighthouse_score: Optional[int] = Field(None, ge=0, le=100)
    lighthouse_details: dict = Field(default_factory=dict)

    # Technical signals
    has_ssl: Optional[bool] = None
    ssl_expiry: Optional[date] = None
    cms_detected: Optional[str] = Field(None, max_length=100)
    cms_version: Optional[str] = Field(None, max_length=50)
    cms_outdated: bool = False
    tech_stack: list = Field(default_factory=list)

    # Funnel/conversion signals
    has_contact_form: Optional[bool] = None
    has_chat_widget: Optional[bool] = None
    has_analytics: Optional[bool] = None
    analytics_providers: list[str] = Field(default_factory=list)

    # Social/presence
    social_links: dict = Field(default_factory=dict)

    # Hiring signals
    active_tech_jobs: int = 0
    job_titles: list[str] = Field(default_factory=list)
    job_board_sources: list[str] = Field(default_factory=list)

    # Company data
    employee_count: Optional[int] = Field(None, ge=0)
    revenue_range: Optional[str] = Field(None, max_length=50)
    founded_year: Optional[int] = Field(None, ge=1800, le=2100)

    # Raw data storage
    raw_data: dict = Field(default_factory=dict)

    # Metadata
    enrichment_source: Optional[str] = Field(None, max_length=100)


class EnrichmentSnapshotResponse(BaseModel):
    """Response schema for enrichment snapshot."""
    id: UUID
    lead_id: UUID
    has_website: Optional[bool]
    domain_parked: bool
    lighthouse_score: Optional[int]
    has_ssl: Optional[bool]
    cms_detected: Optional[str]
    cms_outdated: bool
    has_contact_form: Optional[bool]
    has_analytics: Optional[bool]
    active_tech_jobs: int
    employee_count: Optional[int]
    enrichment_source: Optional[str]
    captured_at: datetime

    class Config:
        from_attributes = True
