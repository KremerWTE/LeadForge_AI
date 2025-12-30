"""Discovery schemas for API validation."""
from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class SearchParameters(BaseModel):
    """Parameters for company discovery search."""
    # Industry filters
    industries: list[str] = Field(default_factory=list, description="Target industries")
    exclude_industries: list[str] = Field(default_factory=list)

    # Size filters
    min_employees: Optional[int] = Field(None, ge=1)
    max_employees: Optional[int] = Field(None, ge=1)
    min_revenue: Optional[int] = Field(None, ge=0, description="Minimum revenue in USD")
    max_revenue: Optional[int] = Field(None, ge=0, description="Maximum revenue in USD")

    # Location filters
    headquarters_states: list[str] = Field(default_factory=list, description="US state codes")
    headquarters_countries: list[str] = Field(default_factory=list, description="Country codes")
    exclude_states: list[str] = Field(default_factory=list)

    # Keywords
    keywords: list[str] = Field(default_factory=list, description="Keywords to search for")
    exclude_keywords: list[str] = Field(default_factory=list)

    # Company type
    founded_after: Optional[int] = Field(None, ge=1900, le=2030)
    founded_before: Optional[int] = Field(None, ge=1900, le=2030)
    public_only: bool = False
    private_only: bool = False

    # Website requirements
    must_have_website: bool = True
    must_have_leadership_page: bool = False


class DiscoverySearchCreate(BaseModel):
    """Create a new discovery search."""
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    parameters: SearchParameters
    max_results: int = Field(50, ge=1, le=100)
    auto_enrich_leadership: bool = True


class DiscoverySearchResponse(BaseModel):
    """Response for a discovery search."""
    id: UUID
    name: str
    description: Optional[str]
    parameters: dict
    max_results: int
    auto_enrich_leadership: bool
    status: str
    last_run_at: Optional[datetime]
    results_count: int
    created_at: datetime

    class Config:
        from_attributes = True


class DiscoverySearchSummary(DiscoverySearchResponse):
    """Summary with stats."""
    total_found: int = 0
    good_count: int = 0
    potential_count: int = 0
    bad_count: int = 0
    unrated_count: int = 0
    converted_count: int = 0
    cto_cio_count: int = 0


class LeadershipContactResponse(BaseModel):
    """Leadership contact info."""
    id: UUID
    full_name: str
    title: str
    is_cto: bool
    is_cio: bool
    is_ceo: bool
    linkedin_url: Optional[str]
    email: Optional[str]
    confidence_score: Optional[int]

    class Config:
        from_attributes = True


class DiscoveredCompanyResponse(BaseModel):
    """Response for a discovered company."""
    id: UUID
    search_id: UUID
    company_name: str
    domain: Optional[str]
    industry: Optional[str]
    sub_industry: Optional[str]
    description: Optional[str]
    employee_count: Optional[int]
    employee_range: Optional[str]
    revenue_amount: Optional[int]
    revenue_range: Optional[str]
    headquarters_city: Optional[str]
    headquarters_state: Optional[str]
    headquarters_country: Optional[str]
    founded_year: Optional[int]
    is_public: bool
    stock_ticker: Optional[str]
    website_exists: Optional[bool]
    has_leadership_page: Optional[bool]
    rating: str
    rating_notes: Optional[str]
    converted_to_lead_id: Optional[UUID]
    discovered_at: datetime
    enriched_at: Optional[datetime]
    data_source: str
    leadership_contacts: list[LeadershipContactResponse] = Field(default_factory=list)

    class Config:
        from_attributes = True


class RatingUpdate(BaseModel):
    """Update company rating."""
    rating: str = Field(..., pattern="^(good|potential|bad|archived)$")
    notes: Optional[str] = None


class ConvertToLeadRequest(BaseModel):
    """Request to convert discovered company to lead."""
    add_notes: Optional[str] = None
