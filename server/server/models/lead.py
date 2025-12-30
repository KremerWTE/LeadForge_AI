"""Lead model - the core entity."""
import uuid
from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, CheckConstraint
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from server.database import Base

if TYPE_CHECKING:
    from server.models.user import User
    from server.models.source import Source
    from server.models.enrichment import EnrichmentSnapshot
    from server.models.scoring import ScoringEvent
    from server.models.page import GeneratedPage
    from server.models.outreach import OutreachTouch
    from server.models.pipeline import PipelineHistory
    from server.models.communication import Contact, CommunicationLog, Task


class LeadStage(str, Enum):
    """Pipeline stages for leads."""
    NEW = "new"
    CONTACTED = "contacted"
    QUALIFIED = "qualified"
    PROPOSAL = "proposal"
    NEGOTIATION = "negotiation"
    WON = "won"
    LOST = "lost"
    ARCHIVED = "archived"


class Lead(Base):
    """
    Core lead entity representing a potential client company.

    Uniqueness is enforced on (normalized_domain, normalized_company_name)
    to prevent duplicates while allowing different companies on the same domain
    or same-named companies with different domains.
    """

    __tablename__ = "leads"
    __table_args__ = (
        CheckConstraint("current_score >= 0 AND current_score <= 100", name="score_range"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )

    # Core identifiers
    company_name: Mapped[str] = mapped_column(String(500), nullable=False)
    normalized_company_name: Mapped[str] = mapped_column(String(500), nullable=False)
    domain: Mapped[str | None] = mapped_column(String(255))
    normalized_domain: Mapped[str | None] = mapped_column(String(255))

    # Classification
    vertical: Mapped[str | None] = mapped_column(String(100))
    sub_vertical: Mapped[str | None] = mapped_column(String(100))

    # Contact info
    primary_contact_name: Mapped[str | None] = mapped_column(String(255))
    primary_contact_email: Mapped[str | None] = mapped_column(String(255))
    primary_contact_phone: Mapped[str | None] = mapped_column(String(50))

    # Company info
    employee_count_range: Mapped[str | None] = mapped_column(String(50))
    headquarters_location: Mapped[str | None] = mapped_column(String(255))
    description: Mapped[str | None] = mapped_column(Text)

    # Current state
    stage: Mapped[str] = mapped_column(String(20), default=LeadStage.NEW.value)
    current_score: Mapped[int] = mapped_column(Integer, default=0)
    score_updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # Notes and tags
    notes: Mapped[str | None] = mapped_column(Text)
    tags: Mapped[list[str]] = mapped_column(ARRAY(String(50)), default=list)

    # Relationships (foreign keys)
    source_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sources.id")
    )
    owner_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id")
    )
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id")
    )

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)
    last_touch_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # Relationships
    source: Mapped["Source | None"] = relationship(back_populates="leads")
    owner: Mapped["User | None"] = relationship(back_populates="owned_leads", foreign_keys=[owner_id])
    created_by_user: Mapped["User | None"] = relationship(back_populates="created_leads", foreign_keys=[created_by])
    enrichment_snapshots: Mapped[list["EnrichmentSnapshot"]] = relationship(back_populates="lead", order_by="desc(EnrichmentSnapshot.captured_at)")
    scoring_events: Mapped[list["ScoringEvent"]] = relationship(back_populates="lead", order_by="desc(ScoringEvent.calculated_at)")
    generated_pages: Mapped[list["GeneratedPage"]] = relationship(back_populates="lead")
    outreach_touches: Mapped[list["OutreachTouch"]] = relationship(back_populates="lead", order_by="desc(OutreachTouch.occurred_at)")
    pipeline_history: Mapped[list["PipelineHistory"]] = relationship(back_populates="lead", order_by="desc(PipelineHistory.changed_at)")

    # Communication tracking relationships
    contacts: Mapped[list["Contact"]] = relationship(back_populates="lead", order_by="desc(Contact.is_primary)")
    communications: Mapped[list["CommunicationLog"]] = relationship(back_populates="lead", order_by="desc(CommunicationLog.occurred_at)")
    tasks: Mapped[list["Task"]] = relationship(back_populates="lead", order_by="Task.due_date")

    @property
    def latest_enrichment(self) -> "EnrichmentSnapshot | None":
        """Get the most recent enrichment snapshot."""
        return self.enrichment_snapshots[0] if self.enrichment_snapshots else None

    @property
    def latest_scoring(self) -> "ScoringEvent | None":
        """Get the most recent scoring event."""
        return self.scoring_events[0] if self.scoring_events else None
