"""Scoring schemas."""
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class ScoreReason(BaseModel):
    """A single reason contributing to the score."""
    code: str
    points: int
    explanation: str


class ScoringEventResponse(BaseModel):
    """Response schema for a scoring event."""
    id: UUID
    lead_id: UUID
    score: int
    previous_score: int | None
    reason_codes: list[ScoreReason]
    scoring_model_version: str
    calculated_at: datetime

    class Config:
        from_attributes = True
