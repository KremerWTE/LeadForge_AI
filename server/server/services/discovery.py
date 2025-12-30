"""
Discovery Service

AI-powered company discovery using your LLM (Claude/ChatGPT).
All free - just uses your existing LLM API key.
"""
import logging
import re
from datetime import datetime
from typing import Optional
from uuid import UUID

import httpx
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from server.models.discovery import (
    DiscoverySearch, DiscoveredCompany, LeadershipContact,
    EnrichmentJob, DiscoveryStatus, LeadRating, DataSource
)
from server.models.lead import Lead
from server.schemas.discovery import SearchParameters
from server.services.llm import LLMService
from server.config import get_settings

logger = logging.getLogger(__name__)


class DiscoveryService:
    """
    AI-powered company discovery service.

    FREE sources used:
    - AI Search (Claude/ChatGPT via your API key)
    - Public website scraping for leadership pages
    - Company website analysis

    No paid data providers required.
    """

    def __init__(self, db: AsyncSession):
        self.db = db
        self.settings = get_settings()
        self.llm = LLMService()

    def _normalize_domain(self, domain: Optional[str]) -> Optional[str]:
        """Normalize domain for deduplication."""
        if not domain:
            return None
        domain = re.sub(r"^https?://", "", domain.lower())
        domain = re.sub(r"^www\.", "", domain)
        return domain.rstrip("/")

    def _normalize_company_name(self, name: str) -> str:
        """Normalize company name for deduplication."""
        name = name.lower().strip()
        name = re.sub(r"\s+(inc\.?|llc\.?|ltd\.?|corp\.?|co\.?|corporation)$", "", name, flags=re.IGNORECASE)
        return re.sub(r"\s+", " ", name)

    def _classify_title(self, title: str) -> dict:
        """Classify a job title into role categories."""
        title_lower = title.lower()
        return {
            "is_cto": "cto" in title_lower or "chief technology" in title_lower,
            "is_cio": "cio" in title_lower or "chief information" in title_lower,
            "is_ceo": "ceo" in title_lower or "chief executive" in title_lower,
            "is_cfo": "cfo" in title_lower or "chief financial" in title_lower,
            "is_vp_engineering": "vp" in title_lower and "engineer" in title_lower,
            "is_vp_technology": "vp" in title_lower and "tech" in title_lower,
            "is_other_technical": any(kw in title_lower for kw in [
                "developer", "architect", "engineering", "technical", "software", "it director",
                "operations director", "fleet manager", "operations manager",
                "pastor", "executive pastor", "lead pastor", "senior pastor",
                "church administrator", "executive director", "ministry director"
            ]),
        }

    def _get_industry_context(self, industries: Optional[list[str]]) -> str:
        """Get industry-specific search guidance for the AI."""
        if not industries:
            return ""

        context_parts = []

        if "Sprinter Van Services" in industries:
            context_parts.append("""**SPRINTER VAN / SERVICE INDUSTRY CONTEXT:**
Look for companies in these categories:
- Mobile service businesses (mobile mechanics, mobile detailing, mobile pet grooming, mobile car wash)
- Sprinter van upfitting companies (commercial van conversion, fleet customization)
- Fleet management and delivery services
- Mobile medical/wellness services (mobile healthcare, mobile labs)
- Food trucks and mobile catering businesses
- Mobile repair services (appliance, HVAC, plumbing that use vans)
- Last-mile delivery companies
- Field service companies with vehicle fleets
These businesses often need websites, booking systems, fleet tracking, and customer management software.""")

        if "Churches & Religious Organizations" in industries:
            context_parts.append("""**CHURCHES & RELIGIOUS ORGANIZATIONS CONTEXT:**
Look for:
- Individual churches and congregations (megachurches, community churches, denomination-specific)
- Multi-site church organizations
- Religious nonprofits and ministries
- Faith-based community organizations
- Church networks and associations
Note: Churches don't have CTOs - look for Executive Pastors, Church Administrators, IT Directors, or Operations staff.
These organizations often need websites, donation systems, member management, streaming/AV systems, and communication tools.""")

        if context_parts:
            return "\n\n".join(context_parts)

        return ""

    async def run_search(self, search_id: UUID) -> DiscoverySearch:
        """
        Execute a discovery search using AI.

        Uses Claude/ChatGPT to find real companies matching your criteria.
        """
        search = await self.db.get(DiscoverySearch, search_id)
        if not search:
            raise ValueError(f"Search {search_id} not found")

        # Update status
        search.status = DiscoveryStatus.RUNNING.value
        await self.db.flush()

        try:
            params = SearchParameters(**search.parameters)

            # Use AI to find companies matching criteria
            logger.info(f"Running AI search for {search.max_results} companies...")
            companies_found = await self._ai_company_search(params, search.max_results)

            # Save discovered companies
            saved_count = 0
            for company_data in companies_found:
                # Check for duplicates in this search
                normalized_name = self._normalize_company_name(company_data["company_name"])
                normalized_domain = self._normalize_domain(company_data.get("domain"))

                existing = await self.db.execute(
                    select(DiscoveredCompany).where(
                        DiscoveredCompany.search_id == search_id,
                        DiscoveredCompany.normalized_company_name == normalized_name
                    )
                )
                if existing.scalar_one_or_none():
                    continue

                company = DiscoveredCompany(
                    search_id=search_id,
                    company_name=company_data["company_name"],
                    normalized_company_name=normalized_name,
                    domain=company_data.get("domain"),
                    normalized_domain=normalized_domain,
                    data_source=DataSource.MANUAL_SEARCH.value,
                    industry=company_data.get("industry"),
                    sub_industry=company_data.get("sub_industry"),
                    description=company_data.get("description"),
                    employee_count=company_data.get("employee_count"),
                    employee_range=company_data.get("employee_range"),
                    revenue_amount=company_data.get("revenue_amount"),
                    revenue_range=company_data.get("revenue_range"),
                    headquarters_city=company_data.get("headquarters_city"),
                    headquarters_state=company_data.get("headquarters_state"),
                    headquarters_country=company_data.get("headquarters_country", "US"),
                    founded_year=company_data.get("founded_year"),
                    is_public=company_data.get("is_public", False),
                    stock_ticker=company_data.get("stock_ticker"),
                    raw_data=company_data,
                )
                self.db.add(company)
                saved_count += 1

                # Queue leadership enrichment if auto-enrich is enabled
                if search.auto_enrich_leadership:
                    await self.db.flush()
                    job = EnrichmentJob(
                        discovered_company_id=company.id,
                        job_type="leadership_search",
                    )
                    self.db.add(job)

            search.status = DiscoveryStatus.COMPLETED.value
            search.last_run_at = datetime.utcnow()
            search.results_count = saved_count
            logger.info(f"Discovery search {search_id} completed: {saved_count} companies found")

        except Exception as e:
            logger.error(f"Discovery search {search_id} failed: {e}")
            search.status = DiscoveryStatus.FAILED.value
            raise

        await self.db.flush()
        return search

    async def _ai_company_search(self, params: SearchParameters, limit: int) -> list[dict]:
        """
        Use AI (Claude/ChatGPT) to find companies matching criteria.

        The AI uses its training knowledge to identify real companies.
        """
        if limit <= 0:
            return []

        # Build detailed prompt for better results
        industries_str = ', '.join(params.industries) if params.industries else 'Any industry'
        states_str = ', '.join(params.headquarters_states) if params.headquarters_states else 'Any US state'
        keywords_str = ', '.join(params.keywords) if params.keywords else 'None'

        size_str = "Any size"
        if params.min_employees or params.max_employees:
            min_emp = params.min_employees or 1
            max_emp = params.max_employees or "unlimited"
            size_str = f"{min_emp} to {max_emp} employees"

        revenue_str = "Any revenue"
        if params.min_revenue or params.max_revenue:
            min_rev = f"${params.min_revenue:,}" if params.min_revenue else "$0"
            max_rev = f"${params.max_revenue:,}" if params.max_revenue else "unlimited"
            revenue_str = f"{min_rev} to {max_rev}"

        # Add industry-specific context
        industry_context = self._get_industry_context(params.industries)

        prompt = f"""You are a business research assistant. Find {limit} REAL companies that match these criteria:

**SEARCH CRITERIA:**
- Industries: {industries_str}
- Company Size: {size_str}
- Revenue Range: {revenue_str}
- Headquarters: {states_str}, USA
- Keywords/Focus: {keywords_str}
- Company Type: {'Public companies only' if params.public_only else 'Private companies only' if params.private_only else 'Both public and private'}

{industry_context}

**REQUIREMENTS:**
1. Only include REAL, existing companies - no fictional ones
2. These should be companies that would benefit from technology consulting, web development, or fractional CTO services
3. Focus on mid-size companies (not Fortune 500, but established businesses)
4. Include their actual website domain if known
5. Be accurate about employee counts and locations

**OUTPUT FORMAT:**
Return a JSON array with exactly this structure (no other text):
[
  {{
    "company_name": "Exact Legal Company Name",
    "domain": "companywebsite.com",
    "industry": "Primary Industry",
    "sub_industry": "Specific Niche",
    "description": "Brief 1-2 sentence description of what they do",
    "employee_count": 150,
    "employee_range": "101-250",
    "revenue_range": "$10M-$50M",
    "headquarters_city": "City Name",
    "headquarters_state": "CA",
    "founded_year": 2010,
    "is_public": false
  }}
]

Return ONLY the JSON array, no explanations or other text.
Generate exactly {limit} companies."""

        try:
            logger.info("Querying AI for company discovery...")
            result = await self.llm.generate_json(prompt)

            if isinstance(result, list):
                # Validate and clean results
                valid_companies = []
                for company in result:
                    if company.get("company_name"):
                        # Ensure employee_count is an int
                        if company.get("employee_count"):
                            try:
                                company["employee_count"] = int(company["employee_count"])
                            except (ValueError, TypeError):
                                company["employee_count"] = None
                        valid_companies.append(company)

                logger.info(f"AI returned {len(valid_companies)} valid companies")
                return valid_companies[:limit]

        except Exception as e:
            logger.error(f"AI company search failed: {e}")

        return []

    async def enrich_leadership(self, company_id: UUID) -> list[LeadershipContact]:
        """
        Search for CTO/CIO leadership for a company.

        1. First checks the company's public website for leadership/team pages
        2. Falls back to AI search if no website or no leadership page found
        """
        company = await self.db.get(DiscoveredCompany, company_id)
        if not company:
            raise ValueError(f"Company {company_id} not found")

        leadership_data = []

        # Try to find leadership page on website
        if company.domain:
            logger.info(f"Checking {company.domain} for leadership page...")
            leadership_url = await self._find_leadership_page(company.domain)

            if leadership_url:
                company.has_leadership_page = True
                company.leadership_page_url = leadership_url
                leadership_data = await self._extract_leadership_from_page(leadership_url, company)
                logger.info(f"Found {len(leadership_data)} leaders on website")

        # Fall back to AI search
        if not leadership_data:
            logger.info(f"Using AI to find leadership for {company.company_name}...")
            leadership_data = await self._ai_leadership_search(company)

        # Save contacts
        saved_contacts = []
        for contact_data in leadership_data:
            if not contact_data.get("full_name"):
                continue

            title_classification = self._classify_title(contact_data.get("title", ""))

            # Only save if they have a technical leadership role
            if not any([
                title_classification["is_cto"],
                title_classification["is_cio"],
                title_classification["is_vp_engineering"],
                title_classification["is_vp_technology"],
                title_classification["is_other_technical"],
            ]):
                continue

            contact = LeadershipContact(
                discovered_company_id=company_id,
                full_name=contact_data["full_name"],
                first_name=contact_data.get("first_name"),
                last_name=contact_data.get("last_name"),
                title=contact_data.get("title", "Unknown"),
                email=contact_data.get("email"),
                linkedin_url=contact_data.get("linkedin_url"),
                data_source=contact_data.get("data_source", DataSource.WEB_ENRICHMENT.value),
                source_url=contact_data.get("source_url"),
                confidence_score=contact_data.get("confidence_score", 50),
                raw_data=contact_data,
                **title_classification,
            )
            self.db.add(contact)
            saved_contacts.append(contact)

        # Update company
        company.enriched_at = datetime.utcnow()
        company.leadership = [
            {"name": c.full_name, "title": c.title, "is_cto": c.is_cto, "is_cio": c.is_cio}
            for c in saved_contacts
        ]

        await self.db.flush()
        logger.info(f"Saved {len(saved_contacts)} leadership contacts for {company.company_name}")
        return saved_contacts

    async def _find_leadership_page(self, domain: str) -> Optional[str]:
        """Find the leadership/team page on a company website."""
        common_paths = [
            "/about/leadership",
            "/about/team",
            "/team",
            "/leadership",
            "/about-us/team",
            "/company/leadership",
            "/about/management",
            "/our-team",
            "/people",
            "/about/people",
            "/executives",
            "/about/executives",
        ]

        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
            for path in common_paths:
                url = f"https://{domain}{path}"
                try:
                    response = await client.head(url, headers={
                        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
                    })
                    if response.status_code == 200:
                        return url
                except Exception:
                    continue

            # Also try the about page itself
            try:
                response = await client.get(f"https://{domain}/about", headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
                })
                if response.status_code == 200 and "team" in response.text.lower():
                    return f"https://{domain}/about"
            except Exception:
                pass

        return None

    async def _extract_leadership_from_page(self, url: str, company: DiscoveredCompany) -> list[dict]:
        """Extract leadership info from a webpage using AI."""
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.get(url, headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
                })
                if response.status_code != 200:
                    return []

                # Get page content, limit size
                html_content = response.text[:15000]

            # Customize roles based on industry
            industry = (company.industry or "").lower()

            if "church" in industry or "religious" in industry:
                roles_focus = """- Lead/Senior Pastor
- Executive Pastor
- Church Administrator
- IT Director
- Operations Director
- Executive Director
- Ministry Directors"""
            elif "sprinter" in industry or "van" in industry or "mobile" in industry or "fleet" in industry:
                roles_focus = """- Owner/Founder
- Operations Director
- Fleet Manager
- General Manager
- IT Director
- Service Manager"""
            else:
                roles_focus = """- CTO (Chief Technology Officer)
- CIO (Chief Information Officer)
- VP of Engineering
- VP of Technology
- Head of Engineering
- Technical Director
- IT Director"""

            prompt = f"""Extract the executive/leadership team members from this company webpage.

**Company:** {company.company_name}
**Page URL:** {url}

**Focus on these roles:**
{roles_focus}

**Page content:**
{html_content}

**Output format (JSON array only):**
[
  {{
    "full_name": "John Smith",
    "first_name": "John",
    "last_name": "Smith",
    "title": "Chief Technology Officer",
    "linkedin_url": "https://linkedin.com/in/... (if found on page)",
    "email": "john@company.com (if found on page)"
  }}
]

Only include people with the leadership roles listed above.
Return [] if no matching leaders found.
Return ONLY the JSON array, no other text."""

            result = await self.llm.generate_json(prompt)
            if isinstance(result, list):
                for contact in result:
                    contact["data_source"] = DataSource.WEB_ENRICHMENT.value
                    contact["source_url"] = url
                    contact["confidence_score"] = 80  # Higher confidence from actual webpage
                return result

        except Exception as e:
            logger.warning(f"Failed to extract leadership from {url}: {e}")

        return []

    async def _ai_leadership_search(self, company: DiscoveredCompany) -> list[dict]:
        """Use AI to find leadership based on company info."""
        # Customize leadership roles based on industry
        industry = (company.industry or "").lower()

        if "church" in industry or "religious" in industry:
            roles_to_search = """- Lead/Senior Pastor
- Executive Pastor
- Church Administrator
- IT Director
- Operations Director
- Executive Director"""
        elif "sprinter" in industry or "van" in industry or "mobile" in industry or "fleet" in industry:
            roles_to_search = """- Owner/Founder
- Operations Director
- Fleet Manager
- General Manager
- IT Director"""
        else:
            roles_to_search = """- CTO (Chief Technology Officer)
- CIO (Chief Information Officer)
- VP of Engineering
- VP of Technology"""

        prompt = f"""Find the key decision-makers and leadership for this company.

**Company:** {company.company_name}
**Industry:** {company.industry or 'Unknown'}
**Size:** {company.employee_range or 'Unknown'} employees
**Location:** {company.headquarters_city or ''}, {company.headquarters_state or 'Unknown'}
**Website:** {company.domain or 'Unknown'}

**Search for these roles:**
{roles_to_search}

**Output format (JSON array only):**
[
  {{
    "full_name": "Person's Full Name",
    "title": "Their Title",
    "linkedin_url": "LinkedIn URL if known",
    "confidence_score": 60
  }}
]

**Important:**
- Only include people you are reasonably confident about
- If you're not sure, return an empty array []
- Don't make up names - only real people
- Return ONLY the JSON array, no other text"""

        try:
            result = await self.llm.generate_json(prompt)
            if isinstance(result, list):
                for contact in result:
                    contact["data_source"] = DataSource.MANUAL_SEARCH.value
                return result
        except Exception as e:
            logger.warning(f"AI leadership search failed for {company.company_name}: {e}")

        return []

    async def convert_to_lead(self, company_id: UUID, user_id: Optional[UUID] = None) -> Lead:
        """Convert a discovered company to a lead for tracking."""
        company = await self.db.get(DiscoveredCompany, company_id)
        if not company:
            raise ValueError(f"Company {company_id} not found")

        if company.converted_to_lead_id:
            existing = await self.db.get(Lead, company.converted_to_lead_id)
            if existing:
                return existing

        # Check for existing lead with same domain
        if company.normalized_domain:
            result = await self.db.execute(
                select(Lead).where(Lead.normalized_domain == company.normalized_domain).limit(1)
            )
            existing = result.scalar_one_or_none()
            if existing:
                company.converted_to_lead_id = existing.id
                company.converted_at = datetime.utcnow()
                await self.db.flush()
                return existing

        # Build location string
        location = None
        if company.headquarters_city and company.headquarters_state:
            location = f"{company.headquarters_city}, {company.headquarters_state}"
        elif company.headquarters_state:
            location = company.headquarters_state

        # Create new lead
        lead = Lead(
            company_name=company.company_name,
            normalized_company_name=company.normalized_company_name,
            domain=company.domain,
            normalized_domain=company.normalized_domain,
            vertical=company.industry,
            sub_vertical=company.sub_industry,
            employee_count_range=company.employee_range,
            headquarters_location=location,
            description=company.description,
            notes=f"Discovered via AI search. Rating: {company.rating}",
            created_by=user_id,
        )
        self.db.add(lead)
        await self.db.flush()

        company.converted_to_lead_id = lead.id
        company.converted_at = datetime.utcnow()

        return lead

    async def get_search_summary(self, search_id: UUID) -> dict:
        """Get summary statistics for a search."""
        result = await self.db.execute(
            select(
                func.count(DiscoveredCompany.id).label("total"),
                func.count(DiscoveredCompany.id).filter(
                    DiscoveredCompany.rating == LeadRating.GOOD.value
                ).label("good"),
                func.count(DiscoveredCompany.id).filter(
                    DiscoveredCompany.rating == LeadRating.POTENTIAL.value
                ).label("potential"),
                func.count(DiscoveredCompany.id).filter(
                    DiscoveredCompany.rating == LeadRating.BAD.value
                ).label("bad"),
                func.count(DiscoveredCompany.id).filter(
                    DiscoveredCompany.rating == LeadRating.UNRATED.value
                ).label("unrated"),
                func.count(DiscoveredCompany.id).filter(
                    DiscoveredCompany.converted_to_lead_id.isnot(None)
                ).label("converted"),
            ).where(DiscoveredCompany.search_id == search_id)
        )
        row = result.one()

        # Count CTO/CIO contacts
        leadership_result = await self.db.execute(
            select(func.count(LeadershipContact.id))
            .join(DiscoveredCompany)
            .where(DiscoveredCompany.search_id == search_id)
            .where(LeadershipContact.is_cto | LeadershipContact.is_cio)
        )
        cto_cio_count = leadership_result.scalar() or 0

        return {
            "total_found": row.total,
            "good_count": row.good,
            "potential_count": row.potential,
            "bad_count": row.bad,
            "unrated_count": row.unrated,
            "converted_count": row.converted,
            "cto_cio_count": cto_cio_count,
        }
