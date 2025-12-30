"""
Bulk Scoring Script

Score all leads that have enrichment data.

Usage: python -m server.scripts.score_all
"""
import argparse
import asyncio

from sqlalchemy import select

from server.database import async_session_factory
from server.models.lead import Lead
from server.models.enrichment import EnrichmentSnapshot
from server.services.scoring import ScoringService


async def score_all_leads(dry_run: bool = False) -> dict:
    """
    Calculate scores for all leads with enrichment data.

    Args:
        dry_run: If True, don't save changes

    Returns:
        Dict with statistics
    """
    stats = {
        "total": 0,
        "scored": 0,
        "skipped": 0,
        "errors": 0,
    }

    async with async_session_factory() as db:
        # Get leads with enrichment
        result = await db.execute(
            select(Lead.id).join(
                EnrichmentSnapshot,
                Lead.id == EnrichmentSnapshot.lead_id
            ).distinct()
        )
        lead_ids = [row[0] for row in result.all()]

        stats["total"] = len(lead_ids)
        print(f"Found {stats['total']} leads with enrichment data")

        scoring_service = ScoringService(db)

        for lead_id in lead_ids:
            try:
                if dry_run:
                    lead = await db.get(Lead, lead_id)
                    result = await scoring_service.calculate_score(lead)
                    print(f"  {lead.company_name}: {result.score}")
                else:
                    event = await scoring_service.score_and_save(lead_id)
                    print(f"  Scored lead {lead_id}: {event.score}")

                stats["scored"] += 1
            except Exception as e:
                print(f"  Error scoring {lead_id}: {e}")
                stats["errors"] += 1

        if not dry_run:
            await db.commit()

    return stats


def main():
    parser = argparse.ArgumentParser(description="Score all leads")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Calculate scores without saving"
    )
    args = parser.parse_args()

    if args.dry_run:
        print("DRY RUN - scores will not be saved\n")

    stats = asyncio.run(score_all_leads(args.dry_run))

    print(f"\nScoring complete:")
    print(f"  Total leads:  {stats['total']}")
    print(f"  Scored:       {stats['scored']}")
    print(f"  Errors:       {stats['errors']}")


if __name__ == "__main__":
    main()
