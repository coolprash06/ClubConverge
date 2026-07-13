import enum
from sqlalchemy import Column, Integer, DateTime, Enum, ForeignKey, UniqueConstraint
from sqlalchemy.sql import func
from app.database import Base

class VoteChoice(str, enum.Enum):
    good_idea = "good_idea"
    not_good_idea = "not_good_idea"

class AvailabilityStatus(str, enum.Enum):
    available = "available"
    unavailable = "unavailable"

class Vote(Base):
    __tablename__ = "votes"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey("events.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    choice = Column(Enum(VoteChoice), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    __table_args__ = (
        UniqueConstraint('event_id', 'user_id', name='_user_event_vote_uc'),
    )

class VolunteerAvailability(Base):
    __tablename__ = "volunteer_availability"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey("events.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    status = Column(Enum(AvailabilityStatus), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    __table_args__ = (
        UniqueConstraint('event_id', 'user_id', name='_user_event_availability_uc'),
    )
