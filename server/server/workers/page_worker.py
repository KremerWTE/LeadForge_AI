"""
Page Generation Worker

Background job for generating AI landing pages.
Run with: rq worker leadforge-queue
"""
import asyncio
import logging
from uuid import UUID

from redis import Redis
from rq import Queue

from server.config import get_settings
from server.database import async_session_factory
from server.services.page_generator import PageGeneratorService
from server.services.scoring import ScoringService

logger = logging.getLogger(__name__)
settings = get_settings()

# Redis connection for job queue
redis_conn = Redis.from_url(settings.redis_url)
queue = Queue("leadforge-queue", connection=redis_conn)


def generate_page_job(lead_id: str, force_regenerate: bool = False):
    """
    Background job to generate a landing page for a lead.

    Args:
        lead_id: UUID of the lead (as string)
        force_regenerate: Whether to regenerate if page exists
    """
    async def _generate():
        async with async_session_factory() as db:
            try:
                generator = PageGeneratorService(db)
                page = await generator.generate_page(
                    UUID(lead_id),
                    force_regenerate=force_regenerate
                )
                await db.commit()
                logger.info(f"Generated page {page.id} for lead {lead_id}")
                return str(page.id)
            except Exception as e:
                await db.rollback()
                logger.error(f"Failed to generate page for lead {lead_id}: {e}")
                raise

    return asyncio.run(_generate())


def score_lead_job(lead_id: str):
    """
    Background job to calculate score for a lead.

    Args:
        lead_id: UUID of the lead (as string)
    """
    async def _score():
        async with async_session_factory() as db:
            try:
                scoring_service = ScoringService(db)
                event = await scoring_service.score_and_save(UUID(lead_id))
                await db.commit()
                logger.info(f"Scored lead {lead_id}: {event.score}")
                return event.score
            except Exception as e:
                await db.rollback()
                logger.error(f"Failed to score lead {lead_id}: {e}")
                raise

    return asyncio.run(_score())


def enqueue_page_generation(lead_id: UUID, force_regenerate: bool = False):
    """Queue a page generation job."""
    job = queue.enqueue(
        generate_page_job,
        str(lead_id),
        force_regenerate,
        job_timeout=120,  # 2 minute timeout
    )
    logger.info(f"Queued page generation job {job.id} for lead {lead_id}")
    return job.id


def enqueue_scoring(lead_id: UUID):
    """Queue a scoring job."""
    job = queue.enqueue(
        score_lead_job,
        str(lead_id),
        job_timeout=30,  # 30 second timeout
    )
    logger.info(f"Queued scoring job {job.id} for lead {lead_id}")
    return job.id
