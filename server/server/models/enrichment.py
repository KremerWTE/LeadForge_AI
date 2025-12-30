"""Enrichment snapshot model."""
import uuid
from datetime import datetime, date
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from server.database import Base

if TYPE_CHECKING:
    from server.models.lead import Lead


class EnrichmentSnapshot(Base):
    """
    Immutable record of enrichment data for a lead at a point in time.

    New enrichments create new snapshots rather than updating existing ones,
    preserving full history of what we knew about a lead and when.
    """

    __tablename__ = "enrichment_snapshots"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    lead_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("leads.id", ondelete="CASCADE"), nullable=False
    )

    # Website analysis
    has_website: Mapped[bool | None] = mapped_column(Boolean)
    domain_parked: Mapped[bool] = mapped_column(Boolean, default=False)
    lighthouse_score: Mapped[int | None] = mapped_column(Integer)
    lighthouse_details: Mapped[dict] = mapped_column(JSONB, default=dict)

    # Technical signals
    has_ssl: Mapped[bool | None] = mapped_column(Boolean)
    ssl_expiry: Mapped[date | None] = mapped_column(Date)
    cms_detected: Mapped[str | None] = mapped_column(String(100))
    cms_version: Mapped[str | None] = mapped_column(String(50))
    cms_outdated: Mapped[bool] = mapped_column(Boolean, default=False)
    tech_stack: Mapped[list] = mapped_column(JSONB, default=list)

    # Funnel/conversion signals
    has_contact_form: Mapped[bool | None] = mapped_column(Boolean)
    has_chat_widget: Mapped[bool | None] = mapped_column(Boolean)
    has_analytics: Mapped[bool | None] = mapped_column(Boolean)
    analytics_providers: Mapped[list[str]] = mapped_column(ARRAY(String(100)), default=list)

    # Social/presence
    social_links: Mapped[dict] = mapped_column(JSONB, default=dict)

    # Hiring signals
    active_tech_jobs: Mapped[int] = mapped_column(Integer, default=0)
    job_titles: Mapped[list[str]] = mapped_column(ARRAY(Text), default=list)
    job_board_sources: Mapped[list[str]] = mapped_column(ARRAY(String(100)), default=list)

    # Company data
    employee_count: Mapped[int | None] = mapped_column(Integer)
    revenue_range: Mapped[str | None] = mapped_column(String(50))
    founded_year: Mapped[int | None] = mapped_column(Integer)

    # Raw data storage
    raw_data: Mapped[dict] = mapped_column(JSONB, default=dict)

    # Metadata
    enrichment_source: Mapped[str | None] = mapped_column(String(100))
    captured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # Relationships
    lead: Mapped["Lead"] = relationship(back_populates="enrichment_snapshots")
