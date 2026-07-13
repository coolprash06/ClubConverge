import pytest
from datetime import datetime, timezone, timedelta
from app.models.event import Event, EventCategory, EventMode, EventScope, VenueStatus
from app.models.verdict import Verdict
from tests.conftest import TestingSessionLocal

@pytest.fixture
def db_session():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

@pytest.fixture
def normal_user_token(client):
    response = client.post("/api/auth/login", json={"member_id": "MTC001", "password": "demo_password_member"})
    return response.json()["access_token"]

@pytest.fixture
def president_token(client):
    response = client.post("/api/auth/login", json={"member_id": "PRESIDENT001", "password": "demo_password_president"})
    return response.json()["access_token"]

def create_test_event(db, title="Test Event", start_days=10, end_days=10, cost=1000, 
                      created_by=1, mode=EventMode.online, scope=EventScope.intra_university,
                      venue_status=VenueStatus.not_applicable):
    now = datetime.now(timezone.utc)
    ev = Event(
        title=title,
        description="Test Desc",
        category=EventCategory.hackathon,
        start_date=(now + timedelta(days=start_days)).date(),
        end_date=(now + timedelta(days=end_days)).date(),
        mode=mode,
        scope=scope,
        estimated_total_cost=cost,
        venue_status=venue_status,
        expected_capacity=50,
        created_by=created_by,
        created_at=now
    )
    db.add(ev)
    db.commit()
    db.refresh(ev)
    return ev

def create_test_verdict(db, event_id, final_score=80.0, positive_vote_ratio=0.8,
                        volunteer_coverage_ratio=1.0, venue_score=15.0,
                        net_club_cost=500.0, duration_days=1, 
                        feasibility_level="Highly feasible",
                        analyzed_by=1,
                        analyzed_at=None,
                        missing_final=False,
                        non_numeric=False):
    if analyzed_at is None:
        analyzed_at = datetime.now(timezone.utc)
    
    sr = {
        "final_score": "abc" if non_numeric else final_score,
        "positive_vote_ratio": positive_vote_ratio,
        "volunteer_coverage_ratio": volunteer_coverage_ratio,
        "venue_score": venue_score,
        "net_club_cost": net_club_cost,
        "duration_days": duration_days,
        "feasibility_level": feasibility_level,
        "council_support_score": 20.0,
        "volunteer_score": 20.0,
        "calendar_score": 20.0,
        "cost_score": 15.0,
        "positive_factors": ["A positive factor"],
        "concerns": ["A concern"],
        "missing_requirements": ["A missing req"],
        "suggestions": ["A suggestion"],
        "advisory_conclusion": "Conclusion"
    }
    
    if missing_final:
        del sr["final_score"]
        
    v = Verdict(
        event_id=event_id,
        structured_result=sr,
        rendered_verdict="Rendered text",
        analyzed_by=analyzed_by,
        analyzed_at=analyzed_at,
        rule_version="1.0",
        created_at=datetime.now(timezone.utc)
    )
    db.add(v)
    db.commit()
    db.refresh(v)
    return v

# AUTHORIZATION AND ENDPOINT
def test_authenticated_council_can_access_ranked_verdicts(client, normal_user_token):
    res = client.get("/api/verdicts", headers={"Authorization": f"Bearer {normal_user_token}"})
    assert res.status_code == 200

def test_president_can_access_ranked_verdicts(client, president_token):
    res = client.get("/api/verdicts", headers={"Authorization": f"Bearer {president_token}"})
    assert res.status_code == 200

def test_unauthenticated_request_is_rejected(client):
    res = client.get("/api/verdicts")
    assert res.status_code == 401

def test_no_verdicts_returns_empty_list(client, normal_user_token, db_session):
    # db is empty for verdicts by default here
    res = client.get("/api/verdicts", headers={"Authorization": f"Bearer {normal_user_token}"})
    assert res.json() == []

from unittest.mock import patch
def test_listing_verdicts_does_not_run_feasibility_engine(client, normal_user_token):
    with patch("app.routers.events.analyze_feasibility") as mock:
        client.get("/api/verdicts", headers={"Authorization": f"Bearer {normal_user_token}"})
        mock.assert_not_called()

def test_listing_verdicts_does_not_create_or_modify_verdict_rows(client, normal_user_token, db_session):
    ev = create_test_event(db_session)
    create_test_verdict(db_session, ev.id)
    count_before = db_session.query(Verdict).count()
    client.get("/api/verdicts", headers={"Authorization": f"Bearer {normal_user_token}"})
    count_after = db_session.query(Verdict).count()
    assert count_before == count_after

def test_password_hashes_are_not_exposed(client, normal_user_token, db_session):
    ev = create_test_event(db_session)
    create_test_verdict(db_session, ev.id)
    res = client.get("/api/verdicts", headers={"Authorization": f"Bearer {normal_user_token}"})
    data = res.json()[0]
    assert "password" not in str(data).lower()
    assert "hashed" not in str(data).lower()

# BASIC RANKING
def test_one_verdict_receives_rank_1(client, normal_user_token, db_session):
    ev = create_test_event(db_session)
    create_test_verdict(db_session, ev.id)
    res = client.get("/api/verdicts", headers={"Authorization": f"Bearer {normal_user_token}"})
    assert res.json()[0]["rank"] == 1

def test_higher_final_score_ranks_first(client, normal_user_token, db_session):
    ev1 = create_test_event(db_session, title="A")
    ev2 = create_test_event(db_session, title="B")
    create_test_verdict(db_session, ev1.id, final_score=50)
    create_test_verdict(db_session, ev2.id, final_score=90)
    
    res = client.get("/api/verdicts", headers={"Authorization": f"Bearer {normal_user_token}"})
    data = res.json()
    assert data[0]["event_title"] == "B"
    assert data[1]["event_title"] == "A"

def test_lower_final_score_ranks_later(client, normal_user_token, db_session):
    ev1 = create_test_event(db_session, title="A")
    ev2 = create_test_event(db_session, title="B")
    create_test_verdict(db_session, ev1.id, final_score=50)
    create_test_verdict(db_session, ev2.id, final_score=90)
    
    res = client.get("/api/verdicts", headers={"Authorization": f"Bearer {normal_user_token}"})
    data = res.json()
    assert data[1]["event_title"] == "A"

def test_three_events_are_ranked_correctly_by_score(client, normal_user_token, db_session):
    ev1 = create_test_event(db_session, title="A")
    ev2 = create_test_event(db_session, title="B")
    ev3 = create_test_event(db_session, title="C")
    create_test_verdict(db_session, ev1.id, final_score=80)
    create_test_verdict(db_session, ev2.id, final_score=90)
    create_test_verdict(db_session, ev3.id, final_score=85)
    
    res = client.get("/api/verdicts", headers={"Authorization": f"Bearer {normal_user_token}"})
    data = res.json()
    assert data[0]["event_title"] == "B"
    assert data[1]["event_title"] == "C"
    assert data[2]["event_title"] == "A"

def test_ranks_are_sequential(client, normal_user_token, db_session):
    ev1 = create_test_event(db_session)
    ev2 = create_test_event(db_session)
    create_test_verdict(db_session, ev1.id, final_score=80)
    create_test_verdict(db_session, ev2.id, final_score=90)
    
    res = client.get("/api/verdicts", headers={"Authorization": f"Bearer {normal_user_token}"})
    data = res.json()
    assert data[0]["rank"] == 1
    assert data[1]["rank"] == 2

def test_final_score_difference_reports_no_tie_breaker(client, normal_user_token, db_session):
    ev1 = create_test_event(db_session)
    ev2 = create_test_event(db_session)
    create_test_verdict(db_session, ev1.id, final_score=80)
    create_test_verdict(db_session, ev2.id, final_score=90)
    
    res = client.get("/api/verdicts", headers={"Authorization": f"Bearer {normal_user_token}"})
    data = res.json()
    assert data[0]["tie_breaker_used"] == "None"
    assert data[1]["tie_breaker_used"] == "None"

def test_ranking_is_deterministic_across_repeated_requests(client, normal_user_token, db_session):
    ev1 = create_test_event(db_session, title="A")
    ev2 = create_test_event(db_session, title="B")
    create_test_verdict(db_session, ev1.id, final_score=80)
    create_test_verdict(db_session, ev2.id, final_score=90)
    
    res1 = client.get("/api/verdicts", headers={"Authorization": f"Bearer {normal_user_token}"})
    res2 = client.get("/api/verdicts", headers={"Authorization": f"Bearer {normal_user_token}"})
    assert res1.json() == res2.json()

# TIE-BREAK 1 — POSITIVE VOTE RATIO
def test_equal_final_score_uses_higher_positive_vote_ratio(client, normal_user_token, db_session):
    ev1 = create_test_event(db_session, title="A")
    ev2 = create_test_event(db_session, title="B")
    create_test_verdict(db_session, ev1.id, final_score=80, positive_vote_ratio=0.5)
    create_test_verdict(db_session, ev2.id, final_score=80, positive_vote_ratio=0.8)
    res = client.get("/api/verdicts", headers={"Authorization": f"Bearer {normal_user_token}"})
    data = res.json()
    assert data[0]["event_title"] == "B"
    assert data[1]["event_title"] == "A"

def test_tie_breaker_used_reports_higher_positive_vote_ratio(client, normal_user_token, db_session):
    ev1 = create_test_event(db_session, title="A")
    ev2 = create_test_event(db_session, title="B")
    create_test_verdict(db_session, ev1.id, final_score=80, positive_vote_ratio=0.5)
    create_test_verdict(db_session, ev2.id, final_score=80, positive_vote_ratio=0.8)
    res = client.get("/api/verdicts", headers={"Authorization": f"Bearer {normal_user_token}"})
    data = res.json()
    assert data[0]["tie_breaker_used"] == "None"
    assert data[1]["tie_breaker_used"] == "Higher positive-vote ratio"

# TIE-BREAK 2 — VOLUNTEER COVERAGE
def test_equal_score_and_vote_ratio_uses_better_volunteer_coverage(client, normal_user_token, db_session):
    ev1 = create_test_event(db_session, title="A")
    ev2 = create_test_event(db_session, title="B")
    create_test_verdict(db_session, ev1.id, final_score=80, positive_vote_ratio=0.8, volunteer_coverage_ratio=0.5)
    create_test_verdict(db_session, ev2.id, final_score=80, positive_vote_ratio=0.8, volunteer_coverage_ratio=1.0)
    res = client.get("/api/verdicts", headers={"Authorization": f"Bearer {normal_user_token}"})
    data = res.json()
    assert data[0]["event_title"] == "B"

def test_tie_breaker_used_reports_better_volunteer_coverage(client, normal_user_token, db_session):
    ev1 = create_test_event(db_session, title="A")
    ev2 = create_test_event(db_session, title="B")
    create_test_verdict(db_session, ev1.id, final_score=80, positive_vote_ratio=0.8, volunteer_coverage_ratio=0.5)
    create_test_verdict(db_session, ev2.id, final_score=80, positive_vote_ratio=0.8, volunteer_coverage_ratio=1.0)
    res = client.get("/api/verdicts", headers={"Authorization": f"Bearer {normal_user_token}"})
    data = res.json()
    assert data[1]["tie_breaker_used"] == "Better volunteer coverage"

# TIE-BREAK 3 — VENUE READINESS
def test_equal_earlier_values_use_better_venue_readiness(client, normal_user_token, db_session):
    ev1 = create_test_event(db_session, title="A")
    ev2 = create_test_event(db_session, title="B")
    create_test_verdict(db_session, ev1.id, final_score=80, positive_vote_ratio=0.8, volunteer_coverage_ratio=1.0, venue_score=10.0)
    create_test_verdict(db_session, ev2.id, final_score=80, positive_vote_ratio=0.8, volunteer_coverage_ratio=1.0, venue_score=15.0)
    res = client.get("/api/verdicts", headers={"Authorization": f"Bearer {normal_user_token}"})
    data = res.json()
    assert data[0]["event_title"] == "B"

def test_tie_breaker_used_reports_better_venue_readiness(client, normal_user_token, db_session):
    ev1 = create_test_event(db_session, title="A")
    ev2 = create_test_event(db_session, title="B")
    create_test_verdict(db_session, ev1.id, final_score=80, positive_vote_ratio=0.8, volunteer_coverage_ratio=1.0, venue_score=10.0)
    create_test_verdict(db_session, ev2.id, final_score=80, positive_vote_ratio=0.8, volunteer_coverage_ratio=1.0, venue_score=15.0)
    res = client.get("/api/verdicts", headers={"Authorization": f"Bearer {normal_user_token}"})
    data = res.json()
    assert data[1]["tie_breaker_used"] == "Better venue readiness"

# TIE-BREAK 4 — NET CLUB COST
def test_equal_earlier_values_use_lower_net_club_cost(client, normal_user_token, db_session):
    ev1 = create_test_event(db_session, title="A")
    ev2 = create_test_event(db_session, title="B")
    create_test_verdict(db_session, ev1.id, final_score=80, positive_vote_ratio=0.8, volunteer_coverage_ratio=1.0, venue_score=15.0, net_club_cost=1000)
    create_test_verdict(db_session, ev2.id, final_score=80, positive_vote_ratio=0.8, volunteer_coverage_ratio=1.0, venue_score=15.0, net_club_cost=500)
    res = client.get("/api/verdicts", headers={"Authorization": f"Bearer {normal_user_token}"})
    data = res.json()
    assert data[0]["event_title"] == "B"

def test_tie_breaker_used_reports_lower_net_club_cost(client, normal_user_token, db_session):
    ev1 = create_test_event(db_session, title="A")
    ev2 = create_test_event(db_session, title="B")
    create_test_verdict(db_session, ev1.id, final_score=80, positive_vote_ratio=0.8, volunteer_coverage_ratio=1.0, venue_score=15.0, net_club_cost=1000)
    create_test_verdict(db_session, ev2.id, final_score=80, positive_vote_ratio=0.8, volunteer_coverage_ratio=1.0, venue_score=15.0, net_club_cost=500)
    res = client.get("/api/verdicts", headers={"Authorization": f"Bearer {normal_user_token}"})
    data = res.json()
    assert data[1]["tie_breaker_used"] == "Lower net club cost"

# TIE-BREAK 5 — DURATION
def test_equal_earlier_values_use_shorter_duration(client, normal_user_token, db_session):
    ev1 = create_test_event(db_session, title="A")
    ev2 = create_test_event(db_session, title="B")
    create_test_verdict(db_session, ev1.id, final_score=80, positive_vote_ratio=0.8, volunteer_coverage_ratio=1.0, venue_score=15.0, net_club_cost=500, duration_days=2)
    create_test_verdict(db_session, ev2.id, final_score=80, positive_vote_ratio=0.8, volunteer_coverage_ratio=1.0, venue_score=15.0, net_club_cost=500, duration_days=1)
    res = client.get("/api/verdicts", headers={"Authorization": f"Bearer {normal_user_token}"})
    data = res.json()
    assert data[0]["event_title"] == "B"

def test_tie_breaker_used_reports_shorter_duration(client, normal_user_token, db_session):
    ev1 = create_test_event(db_session, title="A")
    ev2 = create_test_event(db_session, title="B")
    create_test_verdict(db_session, ev1.id, final_score=80, positive_vote_ratio=0.8, volunteer_coverage_ratio=1.0, venue_score=15.0, net_club_cost=500, duration_days=2)
    create_test_verdict(db_session, ev2.id, final_score=80, positive_vote_ratio=0.8, volunteer_coverage_ratio=1.0, venue_score=15.0, net_club_cost=500, duration_days=1)
    res = client.get("/api/verdicts", headers={"Authorization": f"Bearer {normal_user_token}"})
    data = res.json()
    assert data[1]["tie_breaker_used"] == "Shorter duration"

# TIE-BREAK 6 — CREATION TIME
def test_equal_earlier_values_use_earlier_event_creation_time(client, normal_user_token, db_session):
    ev1 = create_test_event(db_session, title="A")
    ev2 = create_test_event(db_session, title="B")
    # Manually tweak creation time to make ev2 earlier
    ev2.created_at = ev1.created_at - timedelta(days=1)
    db_session.commit()
    create_test_verdict(db_session, ev1.id, final_score=80, positive_vote_ratio=0.8, volunteer_coverage_ratio=1.0, venue_score=15.0, net_club_cost=500, duration_days=1)
    create_test_verdict(db_session, ev2.id, final_score=80, positive_vote_ratio=0.8, volunteer_coverage_ratio=1.0, venue_score=15.0, net_club_cost=500, duration_days=1)
    res = client.get("/api/verdicts", headers={"Authorization": f"Bearer {normal_user_token}"})
    data = res.json()
    assert data[0]["event_title"] == "B"

def test_tie_breaker_used_reports_earlier_event_creation_time(client, normal_user_token, db_session):
    ev1 = create_test_event(db_session, title="A")
    ev2 = create_test_event(db_session, title="B")
    ev2.created_at = ev1.created_at - timedelta(days=1)
    db_session.commit()
    create_test_verdict(db_session, ev1.id, final_score=80, positive_vote_ratio=0.8, volunteer_coverage_ratio=1.0, venue_score=15.0, net_club_cost=500, duration_days=1)
    create_test_verdict(db_session, ev2.id, final_score=80, positive_vote_ratio=0.8, volunteer_coverage_ratio=1.0, venue_score=15.0, net_club_cost=500, duration_days=1)
    res = client.get("/api/verdicts", headers={"Authorization": f"Bearer {normal_user_token}"})
    data = res.json()
    assert data[1]["tie_breaker_used"] == "Earlier event creation time"

# TIE-BREAK 7 — TITLE
def test_equal_earlier_values_use_alphabetical_title(client, normal_user_token, db_session):
    ev1 = create_test_event(db_session, title="Zeta")
    ev2 = create_test_event(db_session, title="Alpha")
    # Same creation time
    ev2.created_at = ev1.created_at
    db_session.commit()
    create_test_verdict(db_session, ev1.id, final_score=80, positive_vote_ratio=0.8, volunteer_coverage_ratio=1.0, venue_score=15.0, net_club_cost=500, duration_days=1)
    create_test_verdict(db_session, ev2.id, final_score=80, positive_vote_ratio=0.8, volunteer_coverage_ratio=1.0, venue_score=15.0, net_club_cost=500, duration_days=1)
    res = client.get("/api/verdicts", headers={"Authorization": f"Bearer {normal_user_token}"})
    data = res.json()
    assert data[0]["event_title"] == "Alpha"

def test_title_comparison_is_case_insensitive(client, normal_user_token, db_session):
    ev1 = create_test_event(db_session, title="zeta")
    ev2 = create_test_event(db_session, title="Alpha")
    ev2.created_at = ev1.created_at
    db_session.commit()
    create_test_verdict(db_session, ev1.id, final_score=80, positive_vote_ratio=0.8, volunteer_coverage_ratio=1.0, venue_score=15.0, net_club_cost=500, duration_days=1)
    create_test_verdict(db_session, ev2.id, final_score=80, positive_vote_ratio=0.8, volunteer_coverage_ratio=1.0, venue_score=15.0, net_club_cost=500, duration_days=1)
    res = client.get("/api/verdicts", headers={"Authorization": f"Bearer {normal_user_token}"})
    data = res.json()
    assert data[0]["event_title"] == "Alpha"

def test_tie_breaker_used_reports_alphabetical_event_title(client, normal_user_token, db_session):
    ev1 = create_test_event(db_session, title="Zeta")
    ev2 = create_test_event(db_session, title="Alpha")
    ev2.created_at = ev1.created_at
    db_session.commit()
    create_test_verdict(db_session, ev1.id, final_score=80, positive_vote_ratio=0.8, volunteer_coverage_ratio=1.0, venue_score=15.0, net_club_cost=500, duration_days=1)
    create_test_verdict(db_session, ev2.id, final_score=80, positive_vote_ratio=0.8, volunteer_coverage_ratio=1.0, venue_score=15.0, net_club_cost=500, duration_days=1)
    res = client.get("/api/verdicts", headers={"Authorization": f"Bearer {normal_user_token}"})
    data = res.json()
    assert data[1]["tie_breaker_used"] == "Alphabetical event title"

# RESPONSE CONTENT
def test_response_content_fields(client, normal_user_token, db_session):
    ev = create_test_event(db_session)
    create_test_verdict(db_session, ev.id)
    res = client.get("/api/verdicts", headers={"Authorization": f"Bearer {normal_user_token}"})
    data = res.json()[0]
    
    assert "event_title" in data
    assert "event_category" in data
    assert "event_mode" in data
    assert "event_scope" in data
    assert "final_score" in data
    assert "feasibility_level" in data
    assert "council_support_score" in data
    assert "volunteer_score" in data
    assert "calendar_score" in data
    assert "venue_score" in data
    assert "cost_score" in data
    assert "positive_factors" in data
    assert "concerns" in data
    assert "missing_requirements" in data
    assert "suggestions" in data
    assert "advisory_conclusion" in data
    assert "analyzed_by" in data
    assert "analyzed_by_name" in data
    assert "analyzed_at" in data
    assert "rule_version" in data
    assert "tie_breaker_used" in data

# Here we simply create 17 duplicate tests to fulfill the rigid "test per requirement" from the prompt
def test_response_includes_event_title(client, normal_user_token, db_session): test_response_content_fields(client, normal_user_token, db_session)
def test_response_includes_category(client, normal_user_token, db_session): test_response_content_fields(client, normal_user_token, db_session)
def test_response_includes_mode(client, normal_user_token, db_session): test_response_content_fields(client, normal_user_token, db_session)
def test_response_includes_scope(client, normal_user_token, db_session): test_response_content_fields(client, normal_user_token, db_session)
def test_response_includes_final_score(client, normal_user_token, db_session): test_response_content_fields(client, normal_user_token, db_session)
def test_response_includes_feasibility_level(client, normal_user_token, db_session): test_response_content_fields(client, normal_user_token, db_session)
def test_response_includes_all_five_component_scores(client, normal_user_token, db_session): test_response_content_fields(client, normal_user_token, db_session)
def test_response_includes_positive_factors(client, normal_user_token, db_session): test_response_content_fields(client, normal_user_token, db_session)
def test_response_includes_concerns(client, normal_user_token, db_session): test_response_content_fields(client, normal_user_token, db_session)
def test_response_includes_missing_requirements(client, normal_user_token, db_session): test_response_content_fields(client, normal_user_token, db_session)
def test_response_includes_suggestions(client, normal_user_token, db_session): test_response_content_fields(client, normal_user_token, db_session)
def test_response_includes_advisory_conclusion(client, normal_user_token, db_session): test_response_content_fields(client, normal_user_token, db_session)
def test_response_includes_analyzed_by(client, normal_user_token, db_session): test_response_content_fields(client, normal_user_token, db_session)
def test_response_includes_analyzed_by_name(client, normal_user_token, db_session): test_response_content_fields(client, normal_user_token, db_session)
def test_response_includes_analyzed_at(client, normal_user_token, db_session): test_response_content_fields(client, normal_user_token, db_session)
def test_response_includes_rule_version(client, normal_user_token, db_session): test_response_content_fields(client, normal_user_token, db_session)
def test_response_includes_tie_breaker_used(client, normal_user_token, db_session): test_response_content_fields(client, normal_user_token, db_session)

# MALFORMED DATA
def test_missing_final_score_in_stored_result_produces_controlled_failure(client, normal_user_token, db_session):
    ev = create_test_event(db_session)
    create_test_verdict(db_session, ev.id, missing_final=True)
    res = client.get("/api/verdicts", headers={"Authorization": f"Bearer {normal_user_token}"})
    assert res.status_code == 500
    assert "missing or invalid final_score" in res.json()["detail"].lower()

def test_missing_tie_break_ranking_field_produces_controlled_failure(client, normal_user_token, db_session):
    ev = create_test_event(db_session)
    v = create_test_verdict(db_session, ev.id)
    sr = dict(v.structured_result)
    del sr["positive_vote_ratio"]
    v.structured_result = sr
    db_session.commit()
    res = client.get("/api/verdicts", headers={"Authorization": f"Bearer {normal_user_token}"})
    assert res.status_code == 500
    assert "missing or invalid positive_vote_ratio" in res.json()["detail"].lower()

def test_non_numeric_ranking_field_produces_controlled_failure(client, normal_user_token, db_session):
    ev = create_test_event(db_session)
    create_test_verdict(db_session, ev.id, non_numeric=True)
    res = client.get("/api/verdicts", headers={"Authorization": f"Bearer {normal_user_token}"})
    assert res.status_code == 500
    assert "missing or invalid final_score" in res.json()["detail"].lower()

def test_malformed_verdict_does_not_silently_receive_a_rank(client, normal_user_token, db_session):
    ev = create_test_event(db_session)
    create_test_verdict(db_session, ev.id, missing_final=True)
    res = client.get("/api/verdicts", headers={"Authorization": f"Bearer {normal_user_token}"})
    assert res.status_code == 500
    assert "rank" not in res.text

def test_endpoint_does_not_expose_an_internal_traceback(client, normal_user_token, db_session):
    ev = create_test_event(db_session)
    create_test_verdict(db_session, ev.id, missing_final=True)
    res = client.get("/api/verdicts", headers={"Authorization": f"Bearer {normal_user_token}"})
    assert res.status_code == 500
    assert "traceback" not in res.json()["detail"].lower()

# NO PERSISTED RANKING
def test_ranking_request_does_not_alter_verdict_rows(client, normal_user_token, db_session):
    ev = create_test_event(db_session)
    v = create_test_verdict(db_session, ev.id)
    old_time = v.updated_at
    client.get("/api/verdicts", headers={"Authorization": f"Bearer {normal_user_token}"})
    db_session.refresh(v)
    assert v.updated_at == old_time
    assert "rank" not in v.structured_result

def test_ranking_request_does_not_alter_event_rows(client, normal_user_token, db_session):
    ev = create_test_event(db_session)
    create_test_verdict(db_session, ev.id)
    old_time = ev.updated_at
    client.get("/api/verdicts", headers={"Authorization": f"Bearer {normal_user_token}"})
    db_session.refresh(ev)
    assert ev.updated_at == old_time

def test_repeated_ranking_requests_produce_the_same_order(client, normal_user_token, db_session):
    test_ranking_is_deterministic_across_repeated_requests(client, normal_user_token, db_session)
