from pydantic import BaseModel, Field, model_validator, computed_field
from datetime import date, datetime
from typing import Optional, Any
from app.models.event import EventCategory, EventMode, EventScope, VenueStatus
from app.schemas.user import UserResponse

class EventBase(BaseModel):
    title: str = Field(..., min_length=1)
    description: str = Field(..., min_length=1)
    category: EventCategory
    start_date: date
    end_date: date
    mode: EventMode
    scope: EventScope
    estimated_total_cost: float = Field(..., ge=0.0)
    
    sponsor_status: bool = False
    sponsor_name: Optional[str] = None
    sponsor_funding: float = Field(default=0.0, ge=0.0)
    sponsor_funding_confirmed: bool = False
    
    volunteers_required: int = Field(default=0, ge=0)
    venue_required: bool = False
    venue_status: VenueStatus
    expected_capacity: int = Field(..., gt=0)
    equipment_required: Optional[str] = None
    notes: Optional[str] = None

class EventCreate(EventBase):
    @model_validator(mode='after')
    def validate_event(self) -> 'EventCreate':
        # Reject whitespace only
        if not self.title.strip():
            raise ValueError("Title must not be blank")
        if not self.description.strip():
            raise ValueError("Description must not be blank")

        # Dates
        if self.end_date < self.start_date:
            raise ValueError("End date cannot be before start date")
        days_diff = (self.end_date - self.start_date).days
        if days_diff > 1:
            raise ValueError("Event cannot be longer than two days")

        # Sponsor funding
        if self.sponsor_funding > self.estimated_total_cost:
            raise ValueError("Sponsor funding cannot exceed estimated total cost")

        if not self.sponsor_status:
            self.sponsor_name = None
            self.sponsor_funding = 0.0
            self.sponsor_funding_confirmed = False
        else:
            if not self.sponsor_name or not self.sponsor_name.strip():
                raise ValueError("Sponsor name is required when sponsor status is true")

        # Mode & Venue
        if self.mode == EventMode.online:
            self.venue_required = False
            self.venue_status = VenueStatus.not_applicable
        elif self.mode == EventMode.offline:
            self.venue_required = True
            if self.venue_status == VenueStatus.not_applicable:
                raise ValueError("Offline event requires a valid venue status")
            if self.volunteers_required < 1:
                raise ValueError("Offline events must require at least one volunteer")

        return self

class EventResponse(EventBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    creator: UserResponse
    verdict: Optional[Any] = Field(default=None, exclude=True)

    @computed_field
    @property
    def duration_display(self) -> str:
        if self.start_date == self.end_date:
            return "One day"
        return "Two days"

    @computed_field
    @property
    def net_club_cost(self) -> float:
        net_cost = self.estimated_total_cost
        if self.sponsor_status and self.sponsor_funding_confirmed:
            net_cost = self.estimated_total_cost - self.sponsor_funding
        return max(0.0, net_cost)

    @computed_field
    @property
    def analysis_status(self) -> str:
        return "Analyzed" if getattr(self, "verdict", None) else "Not analyzed"

    class Config:
        from_attributes = True

