"""
Lead Scoring Service

Implements the transparent heuristic scoring model (0-100).
Each feature contributes a specific number of points with clear reasoning.
"""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from server.models.lead import Lead
from server.models.enrichment import EnrichmentSnapshot
from server.models.scoring import ScoringEvent
from server.config import get_settings


@dataclass
class ScoreReason:
    """A reason contributing to the score."""
    code: str
    points: int
    explanation: str


@dataclass
class ScoringResult:
    """Result of a scoring calculation."""
    score: int
    reasons: list[ScoreReason]
    calculated_at: datetime


class ScoringService:
    """
    Calculates lead scores based on enrichment data.

    The scoring model is transparent and explainable - each feature
    has a clear point value and explanation.
    """

    def __init__(self, db: AsyncSession):
        self.db = db
        self.settings = get_settings()

    async def calculate_score(
        self,
        lead: Lead,
        enrichment: Optional[EnrichmentSnapshot] = None
    ) -> ScoringResult:
        """
        Calculate a lead's score based on enrichment data.

        Args:
            lead: The lead to score
            enrichment: Optional enrichment snapshot (uses latest if not provided)

        Returns:
            ScoringResult with score, reasons, and timestamp
        """
        if enrichment is None:
            # Get latest enrichment snapshot
            result = await self.db.execute(
                select(EnrichmentSnapshot)
                .where(EnrichmentSnapshot.lead_id == lead.id)
                .order_by(EnrichmentSnapshot.captured_at.desc())
                .limit(1)
            )
            enrichment = result.scalar_one_or_none()

        score = 0
        reasons: list[ScoreReason] = []

        if enrichment is None:
            # No enrichment data - can't score accurately
            return ScoringResult(
                score=0,
                reasons=[ScoreReason(
                    code="no_enrichment",
                    points=0,
                    explanation="No enrichment data available - score pending"
                )],
                calculated_at=datetime.utcnow()
            )

        # ===== WEBSITE PRESENCE (0-25 points) =====
        if enrichment.has_website is False or enrichment.domain_parked:
            score += 25
            if enrichment.domain_parked:
                reasons.append(ScoreReason(
                    code="domain_parked",
                    points=25,
                    explanation="Domain is parked - no functional website"
                ))
            else:
                reasons.append(ScoreReason(
                    code="no_website",
                    points=25,
                    explanation="No website detected"
                ))

        # ===== WEBSITE QUALITY (0-20 points) =====
        if enrichment.lighthouse_score is not None:
            if enrichment.lighthouse_score < 30:
                points = 20
                reasons.append(ScoreReason(
                    code="poor_lighthouse",
                    points=points,
                    explanation=f"Very poor site performance (Lighthouse: {enrichment.lighthouse_score}/100)"
                ))
                score += points
            elif enrichment.lighthouse_score < 50:
                points = 15
                reasons.append(ScoreReason(
                    code="low_lighthouse",
                    points=points,
                    explanation=f"Below-average site performance (Lighthouse: {enrichment.lighthouse_score}/100)"
                ))
                score += points
            elif enrichment.lighthouse_score < 70:
                points = 8
                reasons.append(ScoreReason(
                    code="med_lighthouse",
                    points=points,
                    explanation=f"Moderate site performance (Lighthouse: {enrichment.lighthouse_score}/100)"
                ))
                score += points

        # ===== TECHNICAL SIGNALS (0-15 points, capped) =====
        tech_score = 0

        if enrichment.has_ssl is False:
            tech_score += 8
            reasons.append(ScoreReason(
                code="no_ssl",
                points=8,
                explanation="Website lacks SSL certificate (not secure)"
            ))

        if enrichment.cms_outdated:
            points = 7
            tech_score += points
            cms_info = f" ({enrichment.cms_detected})" if enrichment.cms_detected else ""
            reasons.append(ScoreReason(
                code="outdated_cms",
                points=points,
                explanation=f"Outdated CMS version detected{cms_info}"
            ))

        # Cap tech score at 15
        score += min(tech_score, 15)

        # ===== FUNNEL ISSUES (0-10 points) =====
        if enrichment.has_contact_form is False:
            score += 10
            reasons.append(ScoreReason(
                code="no_contact_form",
                points=10,
                explanation="No contact form detected - potential lead capture issue"
            ))

        # ===== ANALYTICS (0-5 points) =====
        if enrichment.has_analytics is False:
            score += 5
            reasons.append(ScoreReason(
                code="no_analytics",
                points=5,
                explanation="No analytics tracking detected - not measuring performance"
            ))

        # ===== HIRING SIGNALS (0-15 points) =====
        if enrichment.active_tech_jobs and enrichment.active_tech_jobs > 0:
            hiring_points = min(enrichment.active_tech_jobs * 5, 15)
            score += hiring_points
            reasons.append(ScoreReason(
                code="hiring_tech",
                points=hiring_points,
                explanation=f"{enrichment.active_tech_jobs} active tech job posting(s) - growth signal"
            ))

        # ===== COMPANY SIZE (0-10 points) =====
        if enrichment.employee_count:
            if 10 <= enrichment.employee_count <= 50:
                score += 10
                reasons.append(ScoreReason(
                    code="smb_sweet_spot",
                    points=10,
                    explanation=f"SMB size ({enrichment.employee_count} employees) - ideal for services"
                ))
            elif 51 <= enrichment.employee_count <= 200:
                score += 7
                reasons.append(ScoreReason(
                    code="growing_company",
                    points=7,
                    explanation=f"Growing company ({enrichment.employee_count} employees)"
                ))

        # ===== VERTICAL BONUS (0-10 points) =====
        # TODO: Make target verticals configurable per user
        target_verticals = ["construction tech", "logistics", "healthcare", "real estate"]
        if lead.vertical and lead.vertical.lower() in [v.lower() for v in target_verticals]:
            score += 10
            reasons.append(ScoreReason(
                code="vertical_match",
                points=10,
                explanation=f"Matches target vertical: {lead.vertical}"
            ))

        # Cap at 100
        final_score = min(score, 100)

        return ScoringResult(
            score=final_score,
            reasons=reasons,
            calculated_at=datetime.utcnow()
        )

    async def score_and_save(
        self,
        lead_id: UUID,
        enrichment_id: Optional[UUID] = None
    ) -> ScoringEvent:
        """
        Calculate and persist a new scoring event.

        Args:
            lead_id: The lead to score
            enrichment_id: Optional specific enrichment snapshot to use

        Returns:
            The created ScoringEvent
        """
        # Get lead
        lead = await self.db.get(Lead, lead_id)
        if not lead:
            raise ValueError(f"Lead {lead_id} not found")

        # Get enrichment if specified
        enrichment = None
        if enrichment_id:
            enrichment = await self.db.get(EnrichmentSnapshot, enrichment_id)

        # Calculate score
        result = await self.calculate_score(lead, enrichment)

        # Create scoring event
        scoring_event = ScoringEvent(
            lead_id=lead_id,
            enrichment_snapshot_id=enrichment.id if enrichment else None,
            score=result.score,
            previous_score=lead.current_score,
            reason_codes=[
                {"code": r.code, "points": r.points, "explanation": r.explanation}
                for r in result.reasons
            ],
            scoring_model_version=self.settings.scoring_model_version,
            calculated_at=result.calculated_at,
        )
        self.db.add(scoring_event)

        # Update lead's current score
        lead.current_score = result.score
        lead.score_updated_at = result.calculated_at

        await self.db.flush()

        return scoring_event
