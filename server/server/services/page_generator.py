"""
Page Generator Service

Generates AI-powered landing pages for leads using enrichment data.
"""
import hashlib
import json
import logging
from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from server.models.lead import Lead
from server.models.enrichment import EnrichmentSnapshot
from server.models.page import GeneratedPage, PageStatus
from server.schemas.page import PageContentSchema
from server.services.llm import LLMService
from server.config import get_settings

logger = logging.getLogger(__name__)


# The prompt template for page generation
PAGE_GENERATION_PROMPT = '''You are writing a personalized outreach landing page for a potential client.

## CONTEXT (from enrichment data)
Company: {company_name}
Industry/Vertical: {vertical}
Website: {domain} ({website_status})
{performance_line}
{tech_issues_line}
{user_notes_line}

## CONSTRAINTS (CRITICAL)
- Only reference facts from the CONTEXT above
- If information is unknown, use phrases like "Based on public-facing signals..." or "Many companies in {vertical}..."
- Never invent specific metrics, revenue figures, or details not provided
- Maintain a helpful, professional tone - NOT salesy or pushy
- Focus on genuine value and solutions

## OUTPUT FORMAT (JSON)
Return ONLY valid JSON with this exact structure:
{{
  "headline": "A compelling but honest headline (max 10 words)",
  "diagnosis": "2-3 sentences summarizing what we observed. Be specific only about provided data.",
  "quick_wins": [
    {{
      "title": "Quick win title (max 50 chars)",
      "description": "1-2 sentences on the improvement and its benefit (max 200 chars)"
    }}
  ],
  "case_study_teaser": {{
    "industry": "Similar industry to the lead",
    "outcome": "Generic but believable outcome statement",
    "note": "Details available on request"
  }},
  "cta_text": "Action-oriented button text (max 30 chars)",
  "faqs": [
    {{
      "question": "Common question (max 100 chars)",
      "answer": "Helpful answer (max 300 chars)"
    }}
  ]
}}

Generate 3 quick wins and 3 FAQs. Return ONLY the JSON, no other text.'''


class PageGeneratorService:
    """
    Generates personalized landing pages for leads.

    Uses enrichment data to create context-aware content
    via LLM, with safeguards against hallucination.
    """

    def __init__(self, db: AsyncSession):
        self.db = db
        self.settings = get_settings()
        self.llm = LLMService()

    def _generate_slug(self, lead: Lead) -> str:
        """Generate a unique, URL-safe slug for a page."""
        # Use company name + a hash of the ID
        base = lead.company_name.lower()
        # Remove non-alphanumeric chars
        base = "".join(c if c.isalnum() else "-" for c in base)
        # Remove consecutive dashes
        while "--" in base:
            base = base.replace("--", "-")
        base = base.strip("-")[:50]

        # Add short hash for uniqueness
        hash_suffix = hashlib.md5(str(lead.id).encode()).hexdigest()[:8]

        return f"{base}-{hash_suffix}"

    def _build_prompt_context(
        self,
        lead: Lead,
        enrichment: Optional[EnrichmentSnapshot]
    ) -> dict:
        """Build the context dict for prompt template."""
        context = {
            "company_name": lead.company_name,
            "vertical": lead.vertical or "General Business",
            "domain": lead.domain or "No domain provided",
        }

        if enrichment is None:
            context["website_status"] = "Not analyzed"
            context["performance_line"] = ""
            context["tech_issues_line"] = ""
        else:
            # Website status
            if enrichment.domain_parked:
                context["website_status"] = "Domain parked - no active website"
            elif enrichment.has_website is False:
                context["website_status"] = "No website detected"
            elif enrichment.has_website:
                context["website_status"] = "Active website"
            else:
                context["website_status"] = "Status unknown"

            # Performance line
            if enrichment.lighthouse_score is not None:
                context["performance_line"] = f"Performance Score: {enrichment.lighthouse_score}/100"
            else:
                context["performance_line"] = ""

            # Tech issues
            issues = []
            if enrichment.has_ssl is False:
                issues.append("missing SSL certificate")
            if enrichment.cms_outdated:
                issues.append(f"outdated CMS ({enrichment.cms_detected or 'unknown'})")
            if enrichment.has_contact_form is False:
                issues.append("no contact form detected")
            if enrichment.has_analytics is False:
                issues.append("no analytics tracking")

            if issues:
                context["tech_issues_line"] = f"Technical Issues Detected: {', '.join(issues)}"
            else:
                context["tech_issues_line"] = ""

        # User notes
        if lead.notes:
            context["user_notes_line"] = f"Additional Context: {lead.notes}"
        else:
            context["user_notes_line"] = ""

        return context

    async def generate_page(
        self,
        lead_id: UUID,
        force_regenerate: bool = False
    ) -> GeneratedPage:
        """
        Generate a landing page for a lead.

        Args:
            lead_id: The lead to generate a page for
            force_regenerate: If True, regenerate even if a page exists

        Returns:
            The GeneratedPage record

        Raises:
            ValueError: If lead not found or missing required fields
        """
        # Get lead with relationships
        result = await self.db.execute(
            select(Lead).where(Lead.id == lead_id)
        )
        lead = result.scalar_one_or_none()

        if not lead:
            raise ValueError(f"Lead {lead_id} not found")

        # Validate minimum required fields
        if not lead.company_name:
            raise ValueError("Lead must have a company name")
        if not lead.domain:
            raise ValueError("Lead must have a domain for page generation")

        # Check for existing page
        existing_result = await self.db.execute(
            select(GeneratedPage)
            .where(GeneratedPage.lead_id == lead_id)
            .order_by(GeneratedPage.version.desc())
            .limit(1)
        )
        existing_page = existing_result.scalar_one_or_none()

        if existing_page and not force_regenerate:
            logger.info(f"Page already exists for lead {lead_id}, returning existing")
            return existing_page

        # Get latest enrichment
        enrichment_result = await self.db.execute(
            select(EnrichmentSnapshot)
            .where(EnrichmentSnapshot.lead_id == lead_id)
            .order_by(EnrichmentSnapshot.captured_at.desc())
            .limit(1)
        )
        enrichment = enrichment_result.scalar_one_or_none()

        # Build prompt context
        context = self._build_prompt_context(lead, enrichment)

        # Format the prompt
        prompt = PAGE_GENERATION_PROMPT.format(**context)

        # Store input context for debugging/regeneration
        input_context = {
            "lead_id": str(lead_id),
            "enrichment_id": str(enrichment.id) if enrichment else None,
            "context": context,
            "prompt_version": self.settings.page_prompt_version,
        }

        # Generate content via LLM
        logger.info(f"Generating page content for lead {lead_id}")
        try:
            content_dict = await self.llm.generate_json(prompt)
        except ValueError as e:
            logger.error(f"Failed to generate page content: {e}")
            raise ValueError(f"Page generation failed: {e}")

        # Validate against schema
        try:
            content = PageContentSchema(**content_dict)
        except ValidationError as e:
            logger.error(f"Generated content failed validation: {e}")
            raise ValueError(f"Generated content invalid: {e}")

        # Determine version
        new_version = (existing_page.version + 1) if existing_page else 1

        # Generate unique slug
        slug = self._generate_slug(lead)
        if existing_page:
            # Keep same slug for regenerations
            slug = existing_page.slug

        # Create new page record
        page = GeneratedPage(
            lead_id=lead_id,
            slug=slug,
            content=content.model_dump(),
            prompt_template_version=self.settings.page_prompt_version,
            llm_model=self.settings.llm_model,
            input_context=input_context,
            status=PageStatus.DRAFT.value,
            version=new_version,
            previous_version_id=existing_page.id if existing_page else None,
            generated_at=datetime.utcnow(),
        )
        self.db.add(page)
        await self.db.flush()

        logger.info(f"Generated page {page.id} for lead {lead_id} (version {new_version})")
        return page

    async def publish_page(self, page_id: UUID) -> GeneratedPage:
        """
        Publish a generated page, making it publicly accessible.

        Args:
            page_id: The page to publish

        Returns:
            The updated GeneratedPage

        Raises:
            ValueError: If page not found
        """
        page = await self.db.get(GeneratedPage, page_id)
        if not page:
            raise ValueError(f"Page {page_id} not found")

        page.status = PageStatus.PUBLISHED.value
        page.published_at = datetime.utcnow()

        await self.db.flush()
        logger.info(f"Published page {page_id}")

        return page
