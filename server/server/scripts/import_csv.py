"""
CSV Import Script

Usage: python -m server.scripts.import_csv path/to/file.csv --source "Source Name"
"""
import argparse
import asyncio
import csv
import re
import sys
from pathlib import Path

from sqlalchemy import select

from server.database import async_session_factory
from server.models.lead import Lead
from server.models.source import Source, SourceType


def normalize_domain(domain: str | None) -> str | None:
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


async def import_csv(filepath: Path, source_name: str) -> dict:
    """
    Import leads from a CSV file.

    Args:
        filepath: Path to the CSV file
        source_name: Name for the import source

    Returns:
        Dict with import statistics
    """
    async with async_session_factory() as db:
        # Create or get source
        result = await db.execute(
            select(Source).where(
                Source.name == source_name,
                Source.source_type == SourceType.CSV_IMPORT.value
            )
        )
        source = result.scalar_one_or_none()

        if not source:
            source = Source(
                name=source_name,
                source_type=SourceType.CSV_IMPORT.value,
                description=f"CSV import: {filepath.name}",
            )
            db.add(source)
            await db.flush()

        stats = {
            "total": 0,
            "imported": 0,
            "duplicates": 0,
            "errors": 0,
        }

        with open(filepath, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)

            # Normalize headers
            if reader.fieldnames:
                reader.fieldnames = [
                    h.lower().strip().replace(" ", "_")
                    for h in reader.fieldnames
                ]

            for row in reader:
                stats["total"] += 1

                company_name = (row.get("company_name") or "").strip()
                if not company_name:
                    stats["errors"] += 1
                    continue

                domain = row.get("domain", "").strip() or None
                normalized_domain = normalize_domain(domain)
                normalized_name = normalize_company_name(company_name)

                # Check duplicate
                existing = await db.execute(
                    select(Lead).where(
                        Lead.normalized_domain == normalized_domain,
                        Lead.normalized_company_name == normalized_name,
                    )
                )
                if existing.scalar_one_or_none():
                    stats["duplicates"] += 1
                    continue

                # Parse tags
                tags = []
                if row.get("tags"):
                    tags = [t.strip() for t in row["tags"].split(",") if t.strip()]

                lead = Lead(
                    company_name=company_name,
                    normalized_company_name=normalized_name,
                    domain=domain,
                    normalized_domain=normalized_domain,
                    vertical=row.get("vertical", "").strip() or None,
                    sub_vertical=row.get("sub_vertical", "").strip() or None,
                    primary_contact_name=row.get("primary_contact_name", "").strip() or None,
                    primary_contact_email=row.get("primary_contact_email", "").strip() or None,
                    primary_contact_phone=row.get("primary_contact_phone", "").strip() or None,
                    employee_count_range=row.get("employee_count_range", "").strip() or None,
                    headquarters_location=row.get("headquarters_location", "").strip() or None,
                    description=row.get("description", "").strip() or None,
                    notes=row.get("notes", "").strip() or None,
                    tags=tags,
                    source_id=source.id,
                )
                db.add(lead)
                stats["imported"] += 1

        await db.commit()

    return stats


def main():
    parser = argparse.ArgumentParser(description="Import leads from CSV")
    parser.add_argument("filepath", type=Path, help="Path to CSV file")
    parser.add_argument(
        "--source",
        default="CSV Import",
        help="Name for the import source"
    )
    args = parser.parse_args()

    if not args.filepath.exists():
        print(f"Error: File not found: {args.filepath}")
        sys.exit(1)

    print(f"Importing from {args.filepath}...")
    stats = asyncio.run(import_csv(args.filepath, args.source))

    print(f"\nImport complete:")
    print(f"  Total rows:  {stats['total']}")
    print(f"  Imported:    {stats['imported']}")
    print(f"  Duplicates:  {stats['duplicates']}")
    print(f"  Errors:      {stats['errors']}")


if __name__ == "__main__":
    main()
