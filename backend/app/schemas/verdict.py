from pydantic import BaseModel, computed_field, Field
from typing import Optional, Any, List, Literal
from datetime import datetime
from app.schemas.event import EventResponse
from app.schemas.user import UserResponse

class VerdictResponse(BaseModel):
    id: int
    event_id: int
    structured_result: dict
    rendered_verdict: str
    ai_verdict: Optional[str] = None
    ai_verdict_status: Literal["generated", "disabled", "unavailable", "invalid_response"] = "disabled"
    analyzed_by: int
    analyzed_at: datetime
    rule_version: str
    created_at: datetime
    updated_at: Optional[datetime] = None

    event: Optional[Any] = Field(default=None, exclude=True)
    analyzer: Optional[Any] = Field(default=None, exclude=True)
    
    @computed_field
    @property
    def event_title(self) -> str:
        # Access the joined/loaded event relationship on the ORM object
        event_obj = getattr(self, "event", None)
        return event_obj.title if event_obj else ""

    @computed_field
    @property
    def analyzed_by_name(self) -> str:
        analyzer_obj = getattr(self, "analyzer", None)
        return analyzer_obj.full_name if analyzer_obj else ""

    class Config:
        from_attributes = True

class RankedVerdictResponse(BaseModel):
    rank: int
    verdict_id: int
    event_id: int
    event_title: str
    event_category: str
    event_mode: str
    event_scope: str
    final_score: float
    feasibility_level: str
    council_support_score: float
    volunteer_score: float
    calendar_score: float
    venue_score: float
    cost_score: float
    positive_vote_ratio: float
    volunteer_coverage_ratio: float
    net_club_cost: float
    duration_days: int
    positive_factors: List[str]
    concerns: List[str]
    missing_requirements: List[str]
    suggestions: List[str]
    advisory_conclusion: str
    ai_verdict: Optional[str] = None
    ai_verdict_status: Literal["generated", "disabled", "unavailable", "invalid_response"] = "disabled"
    analyzed_by: int
    analyzed_by_name: str
    analyzed_at: datetime
    rule_version: str
    tie_breaker_used: str

    class Config:
        from_attributes = True
