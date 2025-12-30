"""
Pipeline API endpoints.

Handles pipeline summary and stage management.
"""
from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from server.database import get_db
from server.models.lead import Lead, LeadStage

router = APIRouter()


@router.get("/summary")
async def get_pipeline_summary(
    db: AsyncSession = Depends(get_db),
):
    """
    Get pipeline summary with counts by stage.

    Returns a dict of stage -> count for the kanban board.
    """
    result = await db.execute(
        select(Lead.stage, func.count(Lead.id))
        .group_by(Lead.stage)
    )
    counts = dict(result.all())

    # Ensure all stages are present
    summary = {}
    for stage in LeadStage:
        summary[stage.value] = counts.get(stage.value, 0)

    # Add total
    summary["total"] = sum(summary.values())

    return summary


@router.get("/stages")
async def list_stages():
    """Get list of available pipeline stages."""
    return [
        {"value": stage.value, "label": stage.value.replace("_", " ").title()}
        for stage in LeadStage
    ]
