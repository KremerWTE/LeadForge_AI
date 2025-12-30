"""
Outreach API endpoints.

Handles logging and retrieving outreach touches.
"""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from server.database import get_db
from server.models.lead import Lead
from server.models.outreach import OutreachTouch
from server.schemas.outreach import TouchCreate, TouchResponse

router = APIRouter()


@router.get("/{lead_id}/touches", response_model=list[TouchResponse])
async def list_touches(
    lead_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get all outreach touches for a lead (newest first)."""
    lead = await db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    result = await db.execute(
        select(OutreachTouch)
        .where(OutreachTouch.lead_id == lead_id)
        .order_by(OutreachTouch.occurred_at.desc())
    )
    touches = result.scalars().all()

    return [TouchResponse.model_validate(t) for t in touches]


@router.post("/{lead_id}/touches", response_model=TouchResponse, status_code=201)
async def log_touch(
    lead_id: UUID,
    touch_data: TouchCreate,
    db: AsyncSession = Depends(get_db),
):
    """
    Log an outreach touch for a lead.

    This is for manual logging in v1. Future versions may
    integrate with email providers for automatic tracking.
    """
    lead = await db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    touch = OutreachTouch(
        lead_id=lead_id,
        **touch_data.model_dump()
    )
    db.add(touch)

    # Update lead's last_touch_at (also handled by trigger, but good to be explicit)
    if lead.last_touch_at is None or touch_data.occurred_at > lead.last_touch_at:
        lead.last_touch_at = touch_data.occurred_at

    await db.flush()

    return TouchResponse.model_validate(touch)


@router.get("/{lead_id}/analytics")
async def get_analytics(
    lead_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """
    Get page analytics for a lead.

    Returns view counts, unique visitors, and CTA clicks.
    """
    lead = await db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    # Get page for this lead
    from server.models.page import GeneratedPage, PageRender
    from sqlalchemy import func

    page_result = await db.execute(
        select(GeneratedPage)
        .where(GeneratedPage.lead_id == lead_id)
        .order_by(GeneratedPage.version.desc())
        .limit(1)
    )
    page = page_result.scalar_one_or_none()

    if not page:
        return {
            "total_views": 0,
            "unique_visitors": 0,
            "cta_clicks": 0,
            "cta_click_rate": 0.0,
        }

    # Get analytics
    stats_result = await db.execute(
        select(
            func.count(PageRender.id).label("total_views"),
            func.count(func.distinct(PageRender.visitor_hash)).label("unique_visitors"),
            func.count(PageRender.id).filter(PageRender.cta_clicked == True).label("cta_clicks"),
        )
        .where(PageRender.page_id == page.id)
    )
    stats = stats_result.one()

    total_views = stats.total_views or 0
    cta_clicks = stats.cta_clicks or 0
    click_rate = (cta_clicks / total_views * 100) if total_views > 0 else 0.0

    return {
        "total_views": total_views,
        "unique_visitors": stats.unique_visitors or 0,
        "cta_clicks": cta_clicks,
        "cta_click_rate": round(click_rate, 2),
    }
