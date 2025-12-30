"""
Page generation API endpoints.

Handles generating, retrieving, and publishing AI landing pages.
"""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from server.database import get_db
from server.models.lead import Lead
from server.models.page import GeneratedPage, PageStatus
from server.schemas.page import GeneratedPageResponse, PageGenerateRequest, PageContentSchema
from server.services.page_generator import PageGeneratorService
from server.config import get_settings

router = APIRouter()


@router.get("/{lead_id}/page", response_model=GeneratedPageResponse)
async def get_page(
    lead_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get the generated page for a lead (latest version)."""
    lead = await db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    result = await db.execute(
        select(GeneratedPage)
        .where(GeneratedPage.lead_id == lead_id)
        .order_by(GeneratedPage.version.desc())
        .limit(1)
    )
    page = result.scalar_one_or_none()

    if not page:
        raise HTTPException(status_code=404, detail="No page generated for this lead")

    settings = get_settings()
    response = GeneratedPageResponse.model_validate(page)
    if page.status == PageStatus.PUBLISHED.value:
        response.public_url = f"{settings.public_site_url}/p/{page.slug}"

    return response


@router.post("/{lead_id}/page", response_model=GeneratedPageResponse, status_code=201)
async def generate_page(
    lead_id: UUID,
    request: PageGenerateRequest = PageGenerateRequest(),
    db: AsyncSession = Depends(get_db),
):
    """
    Generate a landing page for a lead.

    Uses AI to create personalized content based on enrichment data.
    If a page already exists, returns it unless force_regenerate is True.
    """
    lead = await db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    generator = PageGeneratorService(db)

    try:
        page = await generator.generate_page(lead_id, request.force_regenerate)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    settings = get_settings()
    response = GeneratedPageResponse.model_validate(page)
    if page.status == PageStatus.PUBLISHED.value:
        response.public_url = f"{settings.public_site_url}/p/{page.slug}"

    return response


@router.post("/{lead_id}/page/publish", response_model=GeneratedPageResponse)
async def publish_page(
    lead_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """
    Publish the generated page for a lead.

    Makes the page publicly accessible at its slug URL.
    """
    result = await db.execute(
        select(GeneratedPage)
        .where(GeneratedPage.lead_id == lead_id)
        .order_by(GeneratedPage.version.desc())
        .limit(1)
    )
    page = result.scalar_one_or_none()

    if not page:
        raise HTTPException(status_code=404, detail="No page generated for this lead")

    generator = PageGeneratorService(db)
    page = await generator.publish_page(page.id)

    settings = get_settings()
    response = GeneratedPageResponse.model_validate(page)
    response.public_url = f"{settings.public_site_url}/p/{page.slug}"

    return response


@router.get("/{lead_id}/page/versions", response_model=list[GeneratedPageResponse])
async def list_page_versions(
    lead_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get all page versions for a lead (newest first)."""
    lead = await db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    result = await db.execute(
        select(GeneratedPage)
        .where(GeneratedPage.lead_id == lead_id)
        .order_by(GeneratedPage.version.desc())
    )
    pages = result.scalars().all()

    settings = get_settings()
    responses = []
    for page in pages:
        response = GeneratedPageResponse.model_validate(page)
        if page.status == PageStatus.PUBLISHED.value:
            response.public_url = f"{settings.public_site_url}/p/{page.slug}"
        responses.append(response)

    return responses
