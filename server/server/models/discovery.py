"""Discovery models for AI-powered lead finding."""
import uuid
from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, BigInteger
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from server.database import Base

if TYPE_CHECKING:
    from server.models.user import User
    from server.models.lead import Lead


class DiscoveryStatus(str, Enum):
    """Status of a discovery search or enrichment job."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class LeadRating(str, Enum):
    """User rating for discovered companies."""
    UNRATED = "unrated"
    GOOD = "good"
    POTENTIAL = "potential"
    BAD = "bad"
    ARCHIVED = "archived"


class DataSource(str, Enum):
    """Sources for company data."""
    SEC_EDGAR = "sec_edgar"
    CRUNCHBASE = "crunchbase"
    APOLLO = "apollo"
    ZOOMINFO = "zoominfo"
    CLEARBIT = "clearbit"
    LINKEDIN_EXPORT = "linkedin_export"
    MANUAL_SEARCH = "manual_search"
    BUSINESS_REGISTRY = "business_registry"
    WEB_ENRICHMENT = "web_enrichment"


class DiscoverySearch(Base):
    """Saved search configuration for finding companies."""

    __tablename__ = "discovery_searches"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )

    # Search name and description
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)

    # Search parameters
    parameters: Mapped[dict] = mapped_column(JSONB, default=dict)

    # Execution settings
    max_results: Mapped[int] = mapped_column(Integer, default=50)
    auto_enrich_leadership: Mapped[bool] = mapped_column(Boolean, default=True)

    # Status
    status: Mapped[str] = mapped_column(String(20), default=DiscoveryStatus.PENDING.value)
    last_run_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    results_count: Mapped[int] = mapped_column(Integer, default=0)

    # Ownership
    created_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id")
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    # Relationships
    discovered_companies: Mapped[list["DiscoveredCompany"]] = relationship(
        back_populates="search", cascade="all, delete-orphan"
    )


class DiscoveredCompany(Base):
    """A company found during discovery search."""

    __tablename__ = "discovered_companies"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    search_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("discovery_searches.id", ondelete="CASCADE")
    )

    # Company identification
    company_name: Mapped[str] = mapped_column(String(500), nullable=False)
    normalized_company_name: Mapped[str] = mapped_column(String(500), nullable=False)
    domain: Mapped[Optional[str]] = mapped_column(String(255))
    normalized_domain: Mapped[Optional[str]] = mapped_column(String(255))

    # Data source
    data_source: Mapped[str] = mapped_column(String(50), nullable=False)
    source_id: Mapped[Optional[str]] = mapped_column(String(255))

    # Company details
    industry: Mapped[Optional[str]] = mapped_column(String(255))
    sub_industry: Mapped[Optional[str]] = mapped_column(String(255))
    description: Mapped[Optional[str]] = mapped_column(Text)

    # Size metrics
    employee_count: Mapped[Optional[int]] = mapped_column(Integer)
    employee_range: Mapped[Optional[str]] = mapped_column(String(50))
    revenue_amount: Mapped[Optional[int]] = mapped_column(BigInteger)  # In cents
    revenue_range: Mapped[Optional[str]] = mapped_column(String(50))

    # Location
    headquarters_city: Mapped[Optional[str]] = mapped_column(String(255))
    headquarters_state: Mapped[Optional[str]] = mapped_column(String(100))
    headquarters_country: Mapped[Optional[str]] = mapped_column(String(100))

    # Metadata
    founded_year: Mapped[Optional[int]] = mapped_column(Integer)
    is_public: Mapped[bool] = mapped_column(Boolean, default=False)
    stock_ticker: Mapped[Optional[str]] = mapped_column(String(20))

    # Website analysis
    website_exists: Mapped[Optional[bool]] = mapped_column(Boolean)
    website_tech_stack: Mapped[list] = mapped_column(JSONB, default=list)
    has_leadership_page: Mapped[Optional[bool]] = mapped_column(Boolean)
    leadership_page_url: Mapped[Optional[str]] = mapped_column(Text)

    # Leadership summary
    leadership: Mapped[list] = mapped_column(JSONB, default=list)

    # Rating
    rating: Mapped[str] = mapped_column(String(20), default=LeadRating.UNRATED.value)
    rating_notes: Mapped[Optional[str]] = mapped_column(Text)
    rated_by: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"))
    rated_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    # Conversion
    converted_to_lead_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("leads.id")
    )
    converted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    # Raw data
    raw_data: Mapped[dict] = mapped_column(JSONB, default=dict)

    # Timestamps
    discovered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    enriched_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    # Relationships
    search: Mapped["DiscoverySearch"] = relationship(back_populates="discovered_companies")
    leadership_contacts: Mapped[list["LeadershipContact"]] = relationship(
        back_populates="company", cascade="all, delete-orphan"
    )
    converted_lead: Mapped[Optional["Lead"]] = relationship()


class LeadershipContact(Base):
    """Leadership contact found for a company."""

    __tablename__ = "leadership_contacts"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    discovered_company_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("discovered_companies.id", ondelete="CASCADE")
    )

    # Contact details
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    first_name: Mapped[Optional[str]] = mapped_column(String(100))
    last_name: Mapped[Optional[str]] = mapped_column(String(100))
    title: Mapped[str] = mapped_column(String(255), nullable=False)

    # Title classification
    is_cto: Mapped[bool] = mapped_column(Boolean, default=False)
    is_cio: Mapped[bool] = mapped_column(Boolean, default=False)
    is_ceo: Mapped[bool] = mapped_column(Boolean, default=False)
    is_cfo: Mapped[bool] = mapped_column(Boolean, default=False)
    is_vp_engineering: Mapped[bool] = mapped_column(Boolean, default=False)
    is_vp_technology: Mapped[bool] = mapped_column(Boolean, default=False)
    is_other_technical: Mapped[bool] = mapped_column(Boolean, default=False)

    # Contact info
    email: Mapped[Optional[str]] = mapped_column(String(255))
    linkedin_url: Mapped[Optional[str]] = mapped_column(Text)
    twitter_url: Mapped[Optional[str]] = mapped_column(Text)

    # Source
    data_source: Mapped[str] = mapped_column(String(50), nullable=False)
    source_url: Mapped[Optional[str]] = mapped_column(Text)

    # Confidence
    confidence_score: Mapped[Optional[int]] = mapped_column(Integer)

    # Timestamps
    discovered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    # Raw data
    raw_data: Mapped[dict] = mapped_column(JSONB, default=dict)

    # Relationships
    company: Mapped["DiscoveredCompany"] = relationship(back_populates="leadership_contacts")


class EnrichmentJob(Base):
    """Tracks enrichment job progress."""

    __tablename__ = "enrichment_jobs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )

    # Target
    discovered_company_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("discovered_companies.id", ondelete="CASCADE")
    )
    lead_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("leads.id", ondelete="CASCADE")
    )

    # Job type
    job_type: Mapped[str] = mapped_column(String(50), nullable=False)

    # Status
    status: Mapped[str] = mapped_column(String(20), default=DiscoveryStatus.PENDING.value)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    max_attempts: Mapped[int] = mapped_column(Integer, default=3)

    # Results
    result: Mapped[Optional[dict]] = mapped_column(JSONB)
    error_message: Mapped[Optional[str]] = mapped_column(Text)

    # Timing
    queued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
