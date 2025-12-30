"""
Lead API endpoints.

Provides CRUD operations and scoring for leads.
"""
import re
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from server.database import get_db
from server.models.lead import Lead, LeadStage
from server.models.scoring import ScoringEvent
from server.schemas.lead import (
    LeadCreate,
    LeadUpdate,
    LeadSummary,
    LeadDetail,
    LeadList,
    StageUpdate,
    ScoreBreakdown,
)
from server.schemas.scoring import ScoringEventResponse
from server.services.scoring import ScoringService

router = APIRouter()


def normalize_domain(domain: Optional[str]) -> Optional[str]:
    """Normalize a domain for deduplication."""
    if not domain:
        return None
    domain = re.sub(r"^https?://", "", domain.lower())
    domain = re.sub(r"^www\.", "", domain)
    return domain.rstrip("/")


def normalize_company_name(name: str) -> str:
    """Normalize a company name for deduplication."""
    name = name.lower().strip()
    name = re.sub(r"\s+(inc\.?|llc\.?|ltd\.?|corp\.?|co\.?)$", "", name, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", name)


@router.get("", response_model=LeadList)
async def list_leads(
    db: AsyncSession = Depends(get_db),
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=100),
    score_min: Optional[int] = Query(None, ge=0, le=100),
    score_max: Optional[int] = Query(None, ge=0, le=100),
    stage: Optional[str] = None,
    vertical: Optional[str] = None,
    sort: str = Query("score_desc", regex="^(score_desc|score_asc|created_desc|touched_desc)$"),
):
    """
    List leads with filters and pagination.

    - **page**: Page number (starts at 1)
    - **limit**: Items per page (max 100)
    - **score_min/max**: Filter by score range
    - **stage**: Filter by pipeline stage
    - **vertical**: Filter by vertical
    - **sort**: Sort order (score_desc, score_asc, created_desc, touched_desc)
    """
    query = select(Lead)

    # Apply filters
    if score_min is not None:
        query = query.where(Lead.current_score >= score_min)
    if score_max is not None:
        query = query.where(Lead.current_score <= score_max)
    if stage:
        query = query.where(Lead.stage == stage)
    if vertical:
        query = query.where(Lead.vertical == vertical)

    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    # Apply sorting
    if sort == "score_desc":
        query = query.order_by(Lead.current_score.desc())
    elif sort == "score_asc":
        query = query.order_by(Lead.current_score.asc())
    elif sort == "created_desc":
        query = query.order_by(Lead.created_at.desc())
    elif sort == "touched_desc":
        query = query.order_by(Lead.last_touch_at.desc().nullslast())

    # Apply pagination
    offset = (page - 1) * limit
    query = query.offset(offset).limit(limit)

    result = await db.execute(query)
    leads = result.scalars().all()

    pages = (total + limit - 1) // limit  # Ceiling division

    return LeadList(
        data=[LeadSummary.model_validate(lead) for lead in leads],
        total=total,
        page=page,
        pages=pages,
        limit=limit,
    )


@router.post("", response_model=LeadSummary, status_code=201)
async def create_lead(
    lead_data: LeadCreate,
    db: AsyncSession = Depends(get_db),
):
    """
    Create a new lead.

    Automatically normalizes domain and company name for deduplication.
    Returns 409 Conflict if a lead with the same domain/company already exists.
    """
    # Normalize for deduplication
    normalized_domain = normalize_domain(lead_data.domain)
    normalized_name = normalize_company_name(lead_data.company_name)

    # Check for duplicates
    existing = await db.execute(
        select(Lead).where(
            Lead.normalized_domain == normalized_domain,
            Lead.normalized_company_name == normalized_name,
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=409,
            detail="Lead with this domain and company name already exists"
        )

    lead = Lead(
        company_name=lead_data.company_name,
        normalized_company_name=normalized_name,
        domain=lead_data.domain,
        normalized_domain=normalized_domain,
        vertical=lead_data.vertical,
        sub_vertical=lead_data.sub_vertical,
        primary_contact_name=lead_data.primary_contact_name,
        primary_contact_email=lead_data.primary_contact_email,
        primary_contact_phone=lead_data.primary_contact_phone,
        employee_count_range=lead_data.employee_count_range,
        headquarters_location=lead_data.headquarters_location,
        description=lead_data.description,
        notes=lead_data.notes,
        tags=lead_data.tags,
        source_id=lead_data.source_id,
    )
    db.add(lead)
    await db.flush()

    return LeadSummary.model_validate(lead)


@router.get("/{lead_id}", response_model=LeadDetail)
async def get_lead(
    lead_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get detailed information about a lead."""
    lead = await db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    # Get latest scoring for breakdown
    scoring_result = await db.execute(
        select(ScoringEvent)
        .where(ScoringEvent.lead_id == lead_id)
        .order_by(ScoringEvent.calculated_at.desc())
        .limit(1)
    )
    latest_scoring = scoring_result.scalar_one_or_none()

    detail = LeadDetail.model_validate(lead)
    if latest_scoring and latest_scoring.reason_codes:
        detail.score_breakdown = [
            ScoreBreakdown(**r) for r in latest_scoring.reason_codes
        ]

    return detail


@router.patch("/{lead_id}", response_model=LeadSummary)
async def update_lead(
    lead_id: UUID,
    lead_data: LeadUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Update a lead's fields."""
    lead = await db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    update_data = lead_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(lead, field, value)

    # Re-normalize if domain or company name changed
    if "domain" in update_data:
        lead.normalized_domain = normalize_domain(lead.domain)
    if "company_name" in update_data:
        lead.normalized_company_name = normalize_company_name(lead.company_name)

    await db.flush()
    return LeadSummary.model_validate(lead)


@router.delete("/{lead_id}", status_code=204)
async def delete_lead(
    lead_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Delete a lead."""
    lead = await db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    await db.delete(lead)


@router.patch("/{lead_id}/stage", response_model=LeadSummary)
async def update_stage(
    lead_id: UUID,
    stage_data: StageUpdate,
    db: AsyncSession = Depends(get_db),
):
    """
    Update a lead's pipeline stage.

    This is logged to pipeline_history by a database trigger.
    """
    lead = await db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    lead.stage = stage_data.stage
    if stage_data.notes:
        # Append to existing notes
        if lead.notes:
            lead.notes += f"\n\n[Stage change to {stage_data.stage}]: {stage_data.notes}"
        else:
            lead.notes = f"[Stage change to {stage_data.stage}]: {stage_data.notes}"

    await db.flush()
    return LeadSummary.model_validate(lead)


@router.post("/{lead_id}/score", response_model=ScoringEventResponse)
async def trigger_scoring(
    lead_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """
    Trigger a score recalculation for a lead.

    Uses the latest enrichment data to calculate a new score.
    """
    lead = await db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    scoring_service = ScoringService(db)
    scoring_event = await scoring_service.score_and_save(lead_id)

    return ScoringEventResponse.model_validate(scoring_event)
