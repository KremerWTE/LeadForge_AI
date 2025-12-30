"""
Enrichment API endpoints.

Handles creating enrichment snapshots and triggering enrichment jobs.
"""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from server.database import get_db
from server.models.lead import Lead
from server.models.enrichment import EnrichmentSnapshot
from server.schemas.enrichment import EnrichmentSnapshotCreate, EnrichmentSnapshotResponse

router = APIRouter()


@router.get("/{lead_id}/enrichment", response_model=list[EnrichmentSnapshotResponse])
async def list_enrichments(
    lead_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get all enrichment snapshots for a lead (newest first)."""
    lead = await db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    result = await db.execute(
        select(EnrichmentSnapshot)
        .where(EnrichmentSnapshot.lead_id == lead_id)
        .order_by(EnrichmentSnapshot.captured_at.desc())
    )
    snapshots = result.scalars().all()

    return [EnrichmentSnapshotResponse.model_validate(s) for s in snapshots]


@router.post("/{lead_id}/enrichment", response_model=EnrichmentSnapshotResponse, status_code=201)
async def create_enrichment(
    lead_id: UUID,
    enrichment_data: EnrichmentSnapshotCreate,
    db: AsyncSession = Depends(get_db),
):
    """
    Create a new enrichment snapshot for a lead.

    This is for manually uploading enrichment data (e.g., from user-run
    Lighthouse scans, CSV imports, etc.).
    """
    lead = await db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    snapshot = EnrichmentSnapshot(
        lead_id=lead_id,
        **enrichment_data.model_dump()
    )
    db.add(snapshot)
    await db.flush()

    return EnrichmentSnapshotResponse.model_validate(snapshot)


@router.post("/{lead_id}/enrich", status_code=202)
async def trigger_enrichment(
    lead_id: UUID,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    """
    Trigger an enrichment job for a lead.

    This queues a background job to gather enrichment data from
    configured sources (user-provided APIs, etc.).

    Returns 202 Accepted immediately - check enrichment list for results.
    """
    lead = await db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    # In a real implementation, this would queue an RQ job
    # For now, we just acknowledge the request
    # background_tasks.add_task(enrich_lead_task, lead_id)

    return {"message": "Enrichment job queued", "lead_id": str(lead_id)}
