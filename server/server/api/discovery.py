"""
Discovery API endpoints.

Handles company discovery, rating, and conversion to leads.
"""
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from server.database import get_db
from server.models.discovery import (
    DiscoverySearch, DiscoveredCompany, LeadershipContact,
    DiscoveryStatus, LeadRating
)
from server.schemas.discovery import (
    DiscoverySearchCreate, DiscoverySearchResponse, DiscoverySearchSummary,
    DiscoveredCompanyResponse, LeadershipContactResponse,
    RatingUpdate, ConvertToLeadRequest, SearchParameters
)
from server.schemas.lead import LeadSummary
from server.services.discovery import DiscoveryService

router = APIRouter()


# ============================================================================
# DISCOVERY SEARCHES
# ============================================================================

@router.get("/searches", response_model=list[DiscoverySearchSummary])
async def list_searches(
    db: AsyncSession = Depends(get_db),
    status: Optional[str] = None,
    limit: int = Query(20, ge=1, le=100),
):
    """List all discovery searches with summary stats."""
    query = select(DiscoverySearch).order_by(DiscoverySearch.created_at.desc())

    if status:
        query = query.where(DiscoverySearch.status == status)

    query = query.limit(limit)
    result = await db.execute(query)
    searches = result.scalars().all()

    # Get summaries
    discovery_service = DiscoveryService(db)
    summaries = []
    for search in searches:
        summary = await discovery_service.get_search_summary(search.id)
        response = DiscoverySearchSummary(
            id=search.id,
            name=search.name,
            description=search.description,
            parameters=search.parameters,
            max_results=search.max_results,
            auto_enrich_leadership=search.auto_enrich_leadership,
            status=search.status,
            last_run_at=search.last_run_at,
            results_count=search.results_count,
            created_at=search.created_at,
            **summary,
        )
        summaries.append(response)

    return summaries


@router.post("/searches", response_model=DiscoverySearchResponse, status_code=201)
async def create_search(
    data: DiscoverySearchCreate,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    """
    Create and immediately run a discovery search.

    The search runs in the background. Poll the search status to check completion.
    """
    search = DiscoverySearch(
        name=data.name,
        description=data.description,
        parameters=data.parameters.model_dump(),
        max_results=data.max_results,
        auto_enrich_leadership=data.auto_enrich_leadership,
    )
    db.add(search)
    await db.flush()

    # Run search in background
    async def run_search():
        async with db.begin():
            service = DiscoveryService(db)
            await service.run_search(search.id)

    background_tasks.add_task(run_search)

    return DiscoverySearchResponse.model_validate(search)


@router.get("/searches/{search_id}", response_model=DiscoverySearchSummary)
async def get_search(
    search_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get a discovery search with summary stats."""
    search = await db.get(DiscoverySearch, search_id)
    if not search:
        raise HTTPException(status_code=404, detail="Search not found")

    discovery_service = DiscoveryService(db)
    summary = await discovery_service.get_search_summary(search_id)

    return DiscoverySearchSummary(
        id=search.id,
        name=search.name,
        description=search.description,
        parameters=search.parameters,
        max_results=search.max_results,
        auto_enrich_leadership=search.auto_enrich_leadership,
        status=search.status,
        last_run_at=search.last_run_at,
        results_count=search.results_count,
        created_at=search.created_at,
        **summary,
    )


@router.post("/searches/{search_id}/run", status_code=202)
async def rerun_search(
    search_id: UUID,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    """Re-run an existing search."""
    search = await db.get(DiscoverySearch, search_id)
    if not search:
        raise HTTPException(status_code=404, detail="Search not found")

    if search.status == DiscoveryStatus.RUNNING.value:
        raise HTTPException(status_code=400, detail="Search is already running")

    search.status = DiscoveryStatus.PENDING.value
    await db.flush()

    async def run_search():
        async with db.begin():
            service = DiscoveryService(db)
            await service.run_search(search_id)

    background_tasks.add_task(run_search)

    return {"message": "Search queued", "search_id": str(search_id)}


@router.delete("/searches/{search_id}", status_code=204)
async def delete_search(
    search_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Delete a search and all its discovered companies."""
    search = await db.get(DiscoverySearch, search_id)
    if not search:
        raise HTTPException(status_code=404, detail="Search not found")

    await db.delete(search)


# ============================================================================
# DISCOVERED COMPANIES
# ============================================================================

@router.get("/searches/{search_id}/companies", response_model=list[DiscoveredCompanyResponse])
async def list_companies(
    search_id: UUID,
    db: AsyncSession = Depends(get_db),
    rating: Optional[str] = None,
    has_cto_cio: Optional[bool] = None,
    industry: Optional[str] = None,
    min_employees: Optional[int] = None,
    max_employees: Optional[int] = None,
    converted: Optional[bool] = None,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    """List discovered companies with filters."""
    query = (
        select(DiscoveredCompany)
        .options(selectinload(DiscoveredCompany.leadership_contacts))
        .where(DiscoveredCompany.search_id == search_id)
    )

    if rating:
        query = query.where(DiscoveredCompany.rating == rating)

    if industry:
        query = query.where(DiscoveredCompany.industry.ilike(f"%{industry}%"))

    if min_employees is not None:
        query = query.where(DiscoveredCompany.employee_count >= min_employees)

    if max_employees is not None:
        query = query.where(DiscoveredCompany.employee_count <= max_employees)

    if converted is not None:
        if converted:
            query = query.where(DiscoveredCompany.converted_to_lead_id.isnot(None))
        else:
            query = query.where(DiscoveredCompany.converted_to_lead_id.is_(None))

    # Order by rating priority, then employee count
    query = query.order_by(
        # Good first, then potential, then unrated, then bad
        func.array_position(
            ['good', 'potential', 'unrated', 'bad', 'archived'],
            DiscoveredCompany.rating
        ),
        DiscoveredCompany.employee_count.desc().nullslast()
    )

    query = query.offset(offset).limit(limit)
    result = await db.execute(query)
    companies = result.scalars().all()

    # Filter by has_cto_cio if specified
    if has_cto_cio is not None:
        filtered = []
        for company in companies:
            has_target = any(
                c.is_cto or c.is_cio
                for c in company.leadership_contacts
            )
            if has_target == has_cto_cio:
                filtered.append(company)
        companies = filtered

    responses = []
    for company in companies:
        response = DiscoveredCompanyResponse.model_validate(company)
        response.leadership_contacts = [
            LeadershipContactResponse.model_validate(c)
            for c in company.leadership_contacts
        ]
        responses.append(response)

    return responses


@router.get("/companies/{company_id}", response_model=DiscoveredCompanyResponse)
async def get_company(
    company_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get a discovered company with leadership details."""
    result = await db.execute(
        select(DiscoveredCompany)
        .options(selectinload(DiscoveredCompany.leadership_contacts))
        .where(DiscoveredCompany.id == company_id)
    )
    company = result.scalar_one_or_none()

    if not company:
        raise HTTPException(status_code=404, detail="Company not found")

    response = DiscoveredCompanyResponse.model_validate(company)
    response.leadership_contacts = [
        LeadershipContactResponse.model_validate(c)
        for c in company.leadership_contacts
    ]

    return response


@router.patch("/companies/{company_id}/rating", response_model=DiscoveredCompanyResponse)
async def update_rating(
    company_id: UUID,
    data: RatingUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Rate a discovered company (good, potential, bad, archived)."""
    company = await db.get(DiscoveredCompany, company_id)
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")

    company.rating = data.rating
    company.rating_notes = data.notes
    company.rated_at = __import__('datetime').datetime.utcnow()

    await db.flush()

    return DiscoveredCompanyResponse.model_validate(company)


@router.post("/companies/{company_id}/convert", response_model=LeadSummary)
async def convert_to_lead(
    company_id: UUID,
    data: ConvertToLeadRequest = ConvertToLeadRequest(),
    db: AsyncSession = Depends(get_db),
):
    """Convert a discovered company to a lead for tracking."""
    discovery_service = DiscoveryService(db)

    try:
        lead = await discovery_service.convert_to_lead(company_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    if data.add_notes and lead.notes:
        lead.notes += f"\n\n{data.add_notes}"
    elif data.add_notes:
        lead.notes = data.add_notes

    await db.flush()

    return LeadSummary.model_validate(lead)


@router.post("/companies/{company_id}/enrich", status_code=202)
async def enrich_company(
    company_id: UUID,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    """Trigger leadership enrichment for a company."""
    company = await db.get(DiscoveredCompany, company_id)
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")

    async def do_enrichment():
        async with db.begin():
            service = DiscoveryService(db)
            await service.enrich_leadership(company_id)

    background_tasks.add_task(do_enrichment)

    return {"message": "Enrichment queued", "company_id": str(company_id)}


# ============================================================================
# BULK OPERATIONS
# ============================================================================

@router.post("/companies/bulk-rate")
async def bulk_rate_companies(
    company_ids: list[UUID],
    rating: str = Query(..., regex="^(good|potential|bad|archived)$"),
    db: AsyncSession = Depends(get_db),
):
    """Rate multiple companies at once."""
    result = await db.execute(
        select(DiscoveredCompany).where(DiscoveredCompany.id.in_(company_ids))
    )
    companies = result.scalars().all()

    for company in companies:
        company.rating = rating
        company.rated_at = __import__('datetime').datetime.utcnow()

    await db.flush()

    return {"updated": len(companies)}


@router.post("/companies/bulk-convert")
async def bulk_convert_companies(
    company_ids: list[UUID],
    db: AsyncSession = Depends(get_db),
):
    """Convert multiple companies to leads."""
    discovery_service = DiscoveryService(db)
    converted = []
    errors = []

    for company_id in company_ids:
        try:
            lead = await discovery_service.convert_to_lead(company_id)
            converted.append(str(lead.id))
        except Exception as e:
            errors.append({"company_id": str(company_id), "error": str(e)})

    await db.flush()

    return {
        "converted": len(converted),
        "lead_ids": converted,
        "errors": errors,
    }
