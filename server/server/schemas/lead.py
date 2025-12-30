"""Lead schemas."""
from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator
import re


class LeadCreate(BaseModel):
    """Schema for creating a new lead."""
    company_name: str = Field(..., min_length=1, max_length=500)
    domain: Optional[str] = Field(None, max_length=255)
    vertical: Optional[str] = Field(None, max_length=100)
    sub_vertical: Optional[str] = Field(None, max_length=100)
    primary_contact_name: Optional[str] = Field(None, max_length=255)
    primary_contact_email: Optional[str] = Field(None, max_length=255)
    primary_contact_phone: Optional[str] = Field(None, max_length=50)
    employee_count_range: Optional[str] = Field(None, max_length=50)
    headquarters_location: Optional[str] = Field(None, max_length=255)
    description: Optional[str] = None
    notes: Optional[str] = None
    tags: list[str] = Field(default_factory=list)
    source_id: Optional[UUID] = None

    @field_validator("domain")
    @classmethod
    def normalize_domain(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        # Remove protocol and www prefix
        v = re.sub(r"^https?://", "", v.lower())
        v = re.sub(r"^www\.", "", v)
        v = v.rstrip("/")
        return v


class LeadUpdate(BaseModel):
    """Schema for updating a lead."""
    company_name: Optional[str] = Field(None, min_length=1, max_length=500)
    domain: Optional[str] = Field(None, max_length=255)
    vertical: Optional[str] = Field(None, max_length=100)
    sub_vertical: Optional[str] = Field(None, max_length=100)
    primary_contact_name: Optional[str] = Field(None, max_length=255)
    primary_contact_email: Optional[str] = Field(None, max_length=255)
    primary_contact_phone: Optional[str] = Field(None, max_length=50)
    employee_count_range: Optional[str] = Field(None, max_length=50)
    headquarters_location: Optional[str] = Field(None, max_length=255)
    description: Optional[str] = None
    notes: Optional[str] = None
    tags: Optional[list[str]] = None
    owner_id: Optional[UUID] = None


class StageUpdate(BaseModel):
    """Schema for updating lead stage."""
    stage: str = Field(..., pattern="^(new|contacted|qualified|proposal|negotiation|won|lost|archived)$")
    notes: Optional[str] = None


class LeadSummary(BaseModel):
    """Summary view of a lead for list display."""
    id: UUID
    company_name: str
    domain: Optional[str]
    vertical: Optional[str]
    current_score: int
    stage: str
    last_touch_at: Optional[datetime]
    created_at: datetime
    tags: list[str]

    class Config:
        from_attributes = True


class ScoreBreakdown(BaseModel):
    """Single score reason."""
    code: str
    points: int
    explanation: str


class LeadDetail(LeadSummary):
    """Detailed view of a lead."""
    sub_vertical: Optional[str]
    primary_contact_name: Optional[str]
    primary_contact_email: Optional[str]
    primary_contact_phone: Optional[str]
    employee_count_range: Optional[str]
    headquarters_location: Optional[str]
    description: Optional[str]
    notes: Optional[str]
    score_updated_at: Optional[datetime]
    source_id: Optional[UUID]
    owner_id: Optional[UUID]
    updated_at: datetime

    # Computed fields (populated separately)
    score_breakdown: list[ScoreBreakdown] = Field(default_factory=list)

    class Config:
        from_attributes = True


class LeadList(BaseModel):
    """Paginated list of leads."""
    data: list[LeadSummary]
    total: int
    page: int
    pages: int
    limit: int
