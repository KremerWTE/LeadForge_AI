"""Outreach touch model."""
import uuid
from datetime import datetime, date
from enum import Enum
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from server.database import Base

if TYPE_CHECKING:
    from server.models.lead import Lead
    from server.models.user import User


class TouchType(str, Enum):
    """Types of outreach touches."""
    EMAIL = "email"
    CALL = "call"
    LINKEDIN = "linkedin"
    MEETING = "meeting"
    OTHER = "other"


class OutreachTouch(Base):
    """
    Record of an outreach activity for a lead.

    In v1, touches are manually logged. Future versions
    may integrate with email providers for automatic tracking.
    """

    __tablename__ = "outreach_touches"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    lead_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("leads.id", ondelete="CASCADE"), nullable=False
    )

    # Touch details
    touch_type: Mapped[str] = mapped_column(String(20), nullable=False)
    subject: Mapped[str | None] = mapped_column(String(500))
    body: Mapped[str | None] = mapped_column(Text)
    notes: Mapped[str | None] = mapped_column(Text)

    # Response tracking
    got_response: Mapped[bool] = mapped_column(Boolean, default=False)
    response_sentiment: Mapped[str | None] = mapped_column(String(20))  # positive, neutral, negative

    # Scheduling
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    follow_up_date: Mapped[date | None] = mapped_column(Date)

    # Who did it
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id")
    )

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    lead: Mapped["Lead"] = relationship(back_populates="outreach_touches")
