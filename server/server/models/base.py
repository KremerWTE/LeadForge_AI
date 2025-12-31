"""
Base model classes and mixins for SQLAlchemy models.
"""
from datetime import datetime

from sqlalchemy import Column, TIMESTAMP
from sqlalchemy.orm import declared_attr

from server.database import Base


class TimestampMixin:
    """Mixin that adds created_at and updated_at timestamps to models."""

    @declared_attr
    def created_at(cls):
        return Column(
            TIMESTAMP(timezone=True),
            default=datetime.utcnow,
            nullable=False
        )

    @declared_attr
    def updated_at(cls):
        return Column(
            TIMESTAMP(timezone=True),
            default=datetime.utcnow,
            onupdate=datetime.utcnow,
            nullable=False
        )


__all__ = ["Base", "TimestampMixin"]
