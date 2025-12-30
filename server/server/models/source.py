"""Source model - tracks where leads come from."""
import uuid
from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from server.database import Base

if TYPE_CHECKING:
    from server.models.lead import Lead
    from server.models.user import User


class SourceType(str, Enum):
    """Types of lead sources."""
    CSV_IMPORT = "csv_import"
    MANUAL_ENTRY = "manual_entry"
    API_SYNC = "api_sync"
    CRM_EXPORT = "crm_export"
    FORM_SUBMISSION = "form_submission"


class Source(Base):
    """Tracks the origin of leads for compliance and auditing."""

    __tablename__ = "sources"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    source_type: Mapped[str] = mapped_column(String(50), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    config: Mapped[dict] = mapped_column(JSONB, default=dict)
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id")
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    created_by_user: Mapped["User | None"] = relationship(back_populates="created_sources")
    leads: Mapped[list["Lead"]] = relationship(back_populates="source")
