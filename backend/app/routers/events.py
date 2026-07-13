from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload
from typing import List
from app.database import get_db
from app.schemas.event import EventCreate, EventResponse
from app.models.event import Event
from app.models.user import User
from app.auth import require_active_user, require_president
from app.models.verdict import Verdict
from app.schemas.verdict import VerdictResponse

router = APIRouter(prefix="/api/events", tags=["events"])

@router.post("", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
def create_event(
    event_in: EventCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_active_user)
):
    # Enforce created_by internally
    event_data = event_in.model_dump()
    db_event = Event(**event_data, created_by=current_user.id)
    db.add(db_event)
    db.commit()
    db.refresh(db_event)
    return db_event

@router.get("", response_model=List[EventResponse])
def get_events(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_active_user)
):
    events = db.query(Event).options(joinedload(Event.verdict)).order_by(Event.created_at.desc()).all()
    return events

@router.get("/{event_id}", response_model=EventResponse)
def get_event(
    event_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_active_user)
):
    event = db.query(Event).options(joinedload(Event.verdict)).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    return event

from app.models.response import Vote, VolunteerAvailability, VoteChoice, AvailabilityStatus
from app.schemas.response import VoteCreate, VoteResponse, AvailabilityCreate, AvailabilityResponse, EventResponseSummary

@router.put("/{event_id}/vote", response_model=VoteResponse)
def submit_vote(
    event_id: int,
    vote_in: VoteCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_active_user)
):
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    vote = db.query(Vote).filter(Vote.event_id == event_id, Vote.user_id == current_user.id).first()
    if vote:
        vote.choice = vote_in.choice
    else:
        vote = Vote(event_id=event_id, user_id=current_user.id, choice=vote_in.choice)
        db.add(vote)
    
    db.commit()
    db.refresh(vote)
    return vote

@router.put("/{event_id}/availability", response_model=AvailabilityResponse)
def submit_availability(
    event_id: int,
    availability_in: AvailabilityCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_active_user)
):
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    availability = db.query(VolunteerAvailability).filter(VolunteerAvailability.event_id == event_id, VolunteerAvailability.user_id == current_user.id).first()
    if availability:
        availability.status = availability_in.status
    else:
        availability = VolunteerAvailability(event_id=event_id, user_id=current_user.id, status=availability_in.status)
        db.add(availability)
    
    db.commit()
    db.refresh(availability)
    return availability

@router.get("/{event_id}/responses", response_model=EventResponseSummary)
def get_responses(
    event_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_active_user)
):
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    eligible_user_count = 11

    votes = db.query(Vote).filter(Vote.event_id == event_id).all()
    positive_votes = sum(1 for v in votes if v.choice == VoteChoice.good_idea)
    negative_votes = sum(1 for v in votes if v.choice == VoteChoice.not_good_idea)
    total_vote_responses = len(votes)
    vote_non_responses = eligible_user_count - total_vote_responses
    positive_vote_ratio = positive_votes / total_vote_responses if total_vote_responses > 0 else 0.0

    availabilities = db.query(VolunteerAvailability).filter(VolunteerAvailability.event_id == event_id).all()
    available_volunteers = sum(1 for a in availabilities if a.status == AvailabilityStatus.available)
    unavailable_members = sum(1 for a in availabilities if a.status == AvailabilityStatus.unavailable)
    total_availability_responses = len(availabilities)
    availability_non_responses = eligible_user_count - total_availability_responses
    
    volunteers_required = event.volunteers_required
    volunteer_shortage = max(volunteers_required - available_volunteers, 0)
    volunteer_surplus = max(available_volunteers - volunteers_required, 0)
    
    if volunteers_required > 0:
        volunteer_coverage_ratio = min(available_volunteers / volunteers_required, 1.0)
    else:
        volunteer_coverage_ratio = 1.0

    current_user_vote = next((v for v in votes if v.user_id == current_user.id), None)
    current_user_availability = next((a for a in availabilities if a.user_id == current_user.id), None)

    return EventResponseSummary(
        positive_votes=positive_votes,
        negative_votes=negative_votes,
        total_vote_responses=total_vote_responses,
        vote_non_responses=vote_non_responses,
        positive_vote_ratio=positive_vote_ratio,
        available_volunteers=available_volunteers,
        unavailable_members=unavailable_members,
        total_availability_responses=total_availability_responses,
        availability_non_responses=availability_non_responses,
        volunteers_required=volunteers_required,
        volunteer_shortage=volunteer_shortage,
        volunteer_surplus=volunteer_surplus,
        volunteer_coverage_ratio=volunteer_coverage_ratio,
        current_user_vote=current_user_vote,
        current_user_availability=current_user_availability
    )

from sqlalchemy.sql import func
from datetime import datetime, timezone
from app.services.feasibility_engine import FeasibilityInput, analyze_feasibility
from app.services.verdict_renderer import render_verdict
from app.services.groq_ai_verdict import generate_ai_verdict

@router.post("/{event_id}/analyze", response_model=VerdictResponse)
def analyze_event(
    event_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_president)
):
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
        
    votes = db.query(Vote).filter(Vote.event_id == event_id).all()
    pos_votes = sum(1 for v in votes if v.choice == VoteChoice.good_idea)
    neg_votes = sum(1 for v in votes if v.choice == VoteChoice.not_good_idea)
    
    avails = db.query(VolunteerAvailability).filter(VolunteerAvailability.event_id == event_id).all()
    avail_vols = sum(1 for a in avails if a.status == AvailabilityStatus.available)
    unavail_mems = sum(1 for a in avails if a.status == AvailabilityStatus.unavailable)
    
    try:
        inp = FeasibilityInput(
            title=event.title,
            start_date=event.start_date,
            end_date=event.end_date,
            mode=event.mode.value,
            scope=event.scope.value,
            estimated_total_cost=event.estimated_total_cost,
            sponsor_funding=event.sponsor_funding,
            sponsor_funding_confirmed=event.sponsor_funding_confirmed,
            volunteers_required=event.volunteers_required,
            venue_required=event.venue_required,
            venue_status=event.venue_status.value,
            positive_votes=pos_votes,
            negative_votes=neg_votes,
            total_vote_responses=len(votes),
            eligible_user_count=11, # MVP logic
            available_volunteers=avail_vols,
            unavailable_members=unavail_mems,
            total_availability_responses=len(avails)
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
        
    result = analyze_feasibility(inp)
    rendered = render_verdict(event.title, result)
    
    ai_text, ai_status = generate_ai_verdict(event.title, result.model_dump())
    
    verdict = db.query(Verdict).filter(Verdict.event_id == event_id).first()
    if verdict:
        verdict.structured_result = result.model_dump()
        verdict.rendered_verdict = rendered
        verdict.analyzed_by = current_user.id
        verdict.analyzed_at = datetime.now(timezone.utc)
        verdict.rule_version = result.rule_version
        verdict.ai_verdict = ai_text
        verdict.ai_verdict_status = ai_status
    else:
        verdict = Verdict(
            event_id=event_id,
            structured_result=result.model_dump(),
            rendered_verdict=rendered,
            analyzed_by=current_user.id,
            analyzed_at=datetime.now(timezone.utc),
            rule_version=result.rule_version,
            ai_verdict=ai_text,
            ai_verdict_status=ai_status
        )
        db.add(verdict)
    
    db.commit()
    db.refresh(verdict)
    return verdict

@router.get("/{event_id}/verdict", response_model=VerdictResponse)
def get_event_verdict(
    event_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_active_user)
):
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
        
    verdict = db.query(Verdict).filter(Verdict.event_id == event_id).first()
    if not verdict:
        raise HTTPException(status_code=404, detail="Verdict not yet available")
        
    return verdict
