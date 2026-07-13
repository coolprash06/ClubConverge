from sqlalchemy import Column, Integer, String, Boolean, DateTime, Enum, Float, ForeignKey, Date
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import enum
from app.database import Base

class EventCategory(str, enum.Enum):
    hackathon = "hackathon"
    workshop = "workshop"
    competition = "competition"
    design_challenge = "design_challenge"
    coding_challenge = "coding_challenge"
    member_learning_session = "member_learning_session"
    guest_session = "guest_session"
    project_showcase = "project_showcase"
    networking_event = "networking_event"
    other = "other"

class EventMode(str, enum.Enum):
    online = "online"
    offline = "offline"

class EventScope(str, enum.Enum):
    intra_university = "intra_university"
    inter_university = "inter_university"
    public = "public"

class VenueStatus(str, enum.Enum):
    confirmed = "confirmed"
    member_can_reserve = "member_can_reserve"
    available_not_reserved = "available_not_reserved"
    approval_required = "approval_required"
    no_venue_identified = "no_venue_identified"
    not_applicable = "not_applicable"

class Event(Base):
    __tablename__ = "events"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    description = Column(String, nullable=False)
    category = Column(Enum(EventCategory), nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    mode = Column(Enum(EventMode), nullable=False)
    scope = Column(Enum(EventScope), nullable=False)
    estimated_total_cost = Column(Float, nullable=False, default=0.0)
    
    sponsor_status = Column(Boolean, nullable=False, default=False)
    sponsor_name = Column(String, nullable=True)
    sponsor_funding = Column(Float, nullable=False, default=0.0)
    sponsor_funding_confirmed = Column(Boolean, nullable=False, default=False)
    
    volunteers_required = Column(Integer, nullable=False, default=0)
    venue_required = Column(Boolean, nullable=False, default=False)
    venue_status = Column(Enum(VenueStatus), nullable=False)
    expected_capacity = Column(Integer, nullable=False)
    equipment_required = Column(String, nullable=True)
    notes = Column(String, nullable=True)
    
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    creator = relationship("User", back_populates="events")
    verdict = relationship("Verdict", uselist=False, back_populates="event")
