"""Page generation schemas."""
from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class QuickWin(BaseModel):
    """A quick win suggestion for the landing page."""
    title: str = Field(..., max_length=50)
    description: str = Field(..., max_length=200)


class CaseStudyTeaser(BaseModel):
    """A case study teaser for the landing page."""
    industry: str
    outcome: str
    note: str = "Details available on request"


class FAQ(BaseModel):
    """A FAQ item for the landing page."""
    question: str = Field(..., max_length=100)
    answer: str = Field(..., max_length=300)


class PageContentSchema(BaseModel):
    """
    The AI-generated content structure for a landing page.

    This is both the expected output format from the LLM
    and the stored content structure in the database.
    """
    headline: str = Field(..., max_length=100)
    diagnosis: str = Field(..., max_length=500)
    quick_wins: list[QuickWin] = Field(..., min_length=2, max_length=4)
    case_study_teaser: Optional[CaseStudyTeaser] = None
    cta_text: str = Field(..., max_length=30)
    faqs: list[FAQ] = Field(..., min_length=2, max_length=5)


class PageGenerateRequest(BaseModel):
    """Request to generate or regenerate a page."""
    force_regenerate: bool = False


class GeneratedPageResponse(BaseModel):
    """Response schema for a generated page."""
    id: UUID
    lead_id: UUID
    slug: str
    content: PageContentSchema
    status: str
    version: int
    generated_at: datetime
    published_at: Optional[datetime]
    public_url: Optional[str] = None

    class Config:
        from_attributes = True
