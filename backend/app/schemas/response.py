from pydantic import BaseModel
from datetime import datetime
from typing import Optional
from app.models.response import VoteChoice, AvailabilityStatus

class VoteCreate(BaseModel):
    choice: VoteChoice

class VoteResponse(BaseModel):
    id: int
    event_id: int
    user_id: int
    choice: VoteChoice
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class AvailabilityCreate(BaseModel):
    status: AvailabilityStatus

class AvailabilityResponse(BaseModel):
    id: int
    event_id: int
    user_id: int
    status: AvailabilityStatus
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class EventResponseSummary(BaseModel):
    positive_votes: int
    negative_votes: int
    total_vote_responses: int
    vote_non_responses: int
    positive_vote_ratio: float

    available_volunteers: int
    unavailable_members: int
    total_availability_responses: int
    availability_non_responses: int
    volunteers_required: int
    volunteer_shortage: int
    volunteer_surplus: int
    volunteer_coverage_ratio: float

    current_user_vote: Optional[VoteResponse] = None
    current_user_availability: Optional[AvailabilityResponse] = None
