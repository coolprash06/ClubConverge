from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, JSON, Text
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base

class Verdict(Base):
    __tablename__ = "verdicts"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey("events.id"), unique=True, nullable=False)
    structured_result = Column(JSON, nullable=False)
    rendered_verdict = Column(Text, nullable=False)
    ai_verdict = Column(Text, nullable=True)
    ai_verdict_status = Column(String, default="disabled", nullable=False)
    analyzed_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    analyzed_at = Column(DateTime(timezone=True), default=func.now())
    rule_version = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    event = relationship("Event", back_populates="verdict")
    analyzer = relationship("User")
