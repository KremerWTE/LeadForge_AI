"""Scoring event model."""
import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from server.database import Base

if TYPE_CHECKING:
    from server.models.lead import Lead
    from server.models.enrichment import EnrichmentSnapshot


class ScoringEvent(Base):
    """
    Record of a score calculation for a lead.

    Every time we calculate a score, we create a new event to maintain
    full history of how scores changed over time and why.
    """

    __tablename__ = "scoring_events"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    lead_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("leads.id", ondelete="CASCADE"), nullable=False
    )
    enrichment_snapshot_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("enrichment_snapshots.id")
    )

    # Score result
    score: Mapped[int] = mapped_column(Integer, nullable=False)
    previous_score: Mapped[int | None] = mapped_column(Integer)

    # Breakdown with reason codes
    # Example: [{"code": "no_website", "points": 25, "explanation": "No website detected"}]
    reason_codes: Mapped[list] = mapped_column(JSONB, default=list)

    # Metadata
    scoring_model_version: Mapped[str] = mapped_column(String(20), default="v1.0")
    calculated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    # Relationships
    lead: Mapped["Lead"] = relationship(back_populates="scoring_events")
