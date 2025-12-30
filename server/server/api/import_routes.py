"""
Import API endpoints.

Handles CSV import of leads.
"""
import csv
import io
import re
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from server.database import get_db
from server.models.lead import Lead
from server.models.source import Source, SourceType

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


@router.post("/csv")
async def import_csv(
    file: UploadFile = File(...),
    source_name: str = Form("CSV Import"),
    db: AsyncSession = Depends(get_db),
):
    """
    Import leads from a CSV file.

    Expected columns (case-insensitive, optional except company_name):
    - company_name (required)
    - domain
    - vertical
    - sub_vertical
    - primary_contact_name
    - primary_contact_email
    - primary_contact_phone
    - employee_count_range
    - headquarters_location
    - description
    - notes
    - tags (comma-separated)

    Returns summary of import results.
    """
    if not file.filename or not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="File must be a CSV")

    # Create or get source record
    source_result = await db.execute(
        select(Source).where(
            Source.name == source_name,
            Source.source_type == SourceType.CSV_IMPORT.value
        )
    )
    source = source_result.scalar_one_or_none()

    if not source:
        source = Source(
            name=source_name,
            source_type=SourceType.CSV_IMPORT.value,
            description=f"CSV import: {file.filename}",
        )
        db.add(source)
        await db.flush()

    # Read and parse CSV
    content = await file.read()
    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError:
        text = content.decode("latin-1")

    reader = csv.DictReader(io.StringIO(text))

    # Normalize header names
    if reader.fieldnames:
        reader.fieldnames = [f.lower().strip().replace(" ", "_") for f in reader.fieldnames]

    if "company_name" not in (reader.fieldnames or []):
        raise HTTPException(
            status_code=400,
            detail="CSV must have a 'company_name' column"
        )

    results = {
        "total_rows": 0,
        "imported": 0,
        "skipped_duplicates": 0,
        "skipped_invalid": 0,
        "errors": [],
    }

    for row_num, row in enumerate(reader, start=2):  # Start at 2 (header is 1)
        results["total_rows"] += 1

        company_name = (row.get("company_name") or "").strip()
        if not company_name:
            results["skipped_invalid"] += 1
            results["errors"].append(f"Row {row_num}: Missing company_name")
            continue

        domain = row.get("domain", "").strip() or None

        # Normalize for dedup
        normalized_domain = normalize_domain(domain)
        normalized_name = normalize_company_name(company_name)

        # Check for duplicates
        existing = await db.execute(
            select(Lead).where(
                Lead.normalized_domain == normalized_domain,
                Lead.normalized_company_name == normalized_name,
            )
        )
        if existing.scalar_one_or_none():
            results["skipped_duplicates"] += 1
            continue

        # Parse tags
        tags = []
        if row.get("tags"):
            tags = [t.strip() for t in row["tags"].split(",") if t.strip()]

        # Create lead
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
        results["imported"] += 1

    await db.flush()

    return results
