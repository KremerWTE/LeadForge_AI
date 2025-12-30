"""User model."""
import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from server.database import Base

if TYPE_CHECKING:
    from server.models.lead import Lead
    from server.models.source import Source


class User(Base):
    """User account for the admin dashboard."""

    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    owned_leads: Mapped[list["Lead"]] = relationship(back_populates="owner", foreign_keys="Lead.owner_id")
    created_leads: Mapped[list["Lead"]] = relationship(back_populates="created_by_user", foreign_keys="Lead.created_by")
    created_sources: Mapped[list["Source"]] = relationship(back_populates="created_by_user")
