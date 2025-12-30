"""Outreach schemas."""
from datetime import datetime, date
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class TouchCreate(BaseModel):
    """Schema for logging an outreach touch."""
    touch_type: str = Field(..., pattern="^(email|call|linkedin|meeting|other)$")
    subject: Optional[str] = Field(None, max_length=500)
    body: Optional[str] = None
    notes: Optional[str] = None
    got_response: bool = False
    response_sentiment: Optional[str] = Field(None, pattern="^(positive|neutral|negative)$")
    occurred_at: datetime
    follow_up_date: Optional[date] = None


class TouchResponse(BaseModel):
    """Response schema for an outreach touch."""
    id: UUID
    lead_id: UUID
    touch_type: str
    subject: Optional[str]
    notes: Optional[str]
    got_response: bool
    response_sentiment: Optional[str]
    occurred_at: datetime
    follow_up_date: Optional[date]
    created_at: datetime

    class Config:
        from_attributes = True
