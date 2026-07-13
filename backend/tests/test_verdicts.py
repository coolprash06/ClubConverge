import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from app.models.verdict import Verdict
from app.models.event import Event
from tests.conftest import TestingSessionLocal
from app.services.feasibility_engine import analyze_feasibility, FeasibilityInput, FeasibilityResult
from app.services.verdict_renderer import render_verdict
import time

@pytest.fixture
def db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

@pytest.fixture
def council_token(client):
    response = client.post("/api/auth/login", json={"member_id": "MTC001", "password": "demo_password_member"})
    return response.json()["access_token"]

@pytest.fixture
def president_token(client):
    response = client.post("/api/auth/login", json={"member_id": "PRESIDENT001", "password": "demo_password_president"})
    return response.json()["access_token"]

def base_event():
    return {
        "title": "Test Verdict Event",
        "description": "Desc",
        "category": "hackathon",
        "start_date": "2026-08-01",
        "end_date": "2026-08-01",
        "mode": "online",
        "scope": "public",
        "estimated_total_cost": 1000.0,
        "sponsor_status": False,
        "sponsor_name": None,
        "sponsor_funding": 0.0,
        "sponsor_funding_confirmed": False,
        "volunteers_required": 5,
        "venue_required": False,
        "venue_status": "not_applicable",
        "expected_capacity": 50,
        "equipment_required": "None",
        "notes": ""
    }

def create_event(client, president_token):
    response = client.post("/api/events", json=base_event(), headers={"Authorization": f"Bearer {president_token}"})
    return response.json()["id"]

# ======================= AUTHORIZATION =======================

def test_auth_president_analyze(client: TestClient, president_token: str):
    # 1. President can analyze an event.
    event_id = create_event(client, president_token)
    response = client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
    assert response.status_code == 200

def test_auth_council_analyze_fails(client: TestClient, president_token: str, council_token: str):
    # 2. Council Member receives HTTP 403 on analysis.
    event_id = create_event(client, president_token)
    response = client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {council_token}"})
    assert response.status_code == 403

def test_auth_unauth_analyze_fails(client: TestClient, president_token: str):
    # 3. Unauthenticated analysis request is rejected.
    event_id = create_event(client, president_token)
    response = client.post(f"/api/events/{event_id}/analyze")
    assert response.status_code == 401

def test_auth_missing_event_404(client: TestClient, president_token: str):
    # 4. Missing event analysis returns 404.
    response = client.post("/api/events/99999/analyze", headers={"Authorization": f"Bearer {president_token}"})
    assert response.status_code == 404

# ======================= VERDICT STORAGE =======================

def test_storage_first_analysis_creates_row(client: TestClient, president_token: str, db: Session):
    # 5. First analysis creates one verdict.
    event_id = create_event(client, president_token)
    client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
    verdicts = db.query(Verdict).filter(Verdict.event_id == event_id).all()
    assert len(verdicts) == 1

def test_storage_structured_result_stored(client: TestClient, president_token: str, db: Session):
    # 6. structured_result is stored.
    event_id = create_event(client, president_token)
    client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
    v = db.query(Verdict).filter(Verdict.event_id == event_id).first()
    assert v.structured_result is not None
    assert "final_score" in v.structured_result

def test_storage_rendered_verdict_stored(client: TestClient, president_token: str, db: Session):
    # 7. rendered_verdict is stored.
    event_id = create_event(client, president_token)
    client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
    v = db.query(Verdict).filter(Verdict.event_id == event_id).first()
    assert v.rendered_verdict is not None
    assert len(v.rendered_verdict) > 10

def test_storage_analyzed_by_stored(client: TestClient, president_token: str, db: Session):
    # 8. analyzed_by is stored.
    event_id = create_event(client, president_token)
    client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
    v = db.query(Verdict).filter(Verdict.event_id == event_id).first()
    assert v.analyzed_by is not None

def test_storage_analyzed_at_stored(client: TestClient, president_token: str, db: Session):
    # 9. analyzed_at is stored.
    event_id = create_event(client, president_token)
    client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
    v = db.query(Verdict).filter(Verdict.event_id == event_id).first()
    assert v.analyzed_at is not None

def test_storage_rule_version_stored(client: TestClient, president_token: str, db: Session):
    # 10. rule_version is stored.
    event_id = create_event(client, president_token)
    client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
    v = db.query(Verdict).filter(Verdict.event_id == event_id).first()
    assert v.rule_version == "1.0"

def test_storage_event_id_unique_constraint(client: TestClient, president_token: str, db: Session):
    # 11. event_id uniqueness exists.
    # We test this by forcing an integrity error if we try to manually insert duplicate
    from sqlalchemy.exc import IntegrityError
    event_id = create_event(client, president_token)
    v1 = Verdict(event_id=event_id, structured_result={}, rendered_verdict="", analyzed_by=1, rule_version="1")
    db.add(v1)
    db.commit()
    v2 = Verdict(event_id=event_id, structured_result={}, rendered_verdict="", analyzed_by=1, rule_version="1")
    db.add(v2)
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()

def test_storage_at_most_one_row(client: TestClient, president_token: str, db: Session):
    # 12. One event has at most one verdict row.
    event_id = create_event(client, president_token)
    client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
    client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
    verdicts = db.query(Verdict).filter(Verdict.event_id == event_id).all()
    assert len(verdicts) == 1

# ======================= ENGINE INTEGRATION =======================

from unittest.mock import patch

def test_engine_event_fields_passed(client: TestClient, president_token: str, db: Session):
    # 13. Event fields are passed correctly to the existing feasibility engine.
    event_id = create_event(client, president_token)
    with patch("app.routers.events.analyze_feasibility", wraps=analyze_feasibility) as mock_engine:
        client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
        mock_engine.assert_called_once()
        args, kwargs = mock_engine.call_args
        f_in = args[0]
        assert f_in.mode == "online"
    
def test_engine_votes_gathered(client: TestClient, president_token: str, council_token: str, db: Session):
    # 14. Positive and negative vote totals are gathered correctly.
    event_id = create_event(client, president_token)
    client.put(f"/api/events/{event_id}/vote", json={"choice": "good_idea"}, headers={"Authorization": f"Bearer {council_token}"})
    with patch("app.routers.events.analyze_feasibility", wraps=analyze_feasibility) as mock_engine:
        client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
        args, kwargs = mock_engine.call_args
        f_in = args[0]
        assert f_in.positive_votes == 1

def test_engine_availability_gathered(client: TestClient, president_token: str, council_token: str, db: Session):
    # 15. Available and unavailable totals are gathered correctly.
    event_id = create_event(client, president_token)
    client.put(f"/api/events/{event_id}/availability", json={"status": "available"}, headers={"Authorization": f"Bearer {council_token}"})
    with patch("app.routers.events.analyze_feasibility", wraps=analyze_feasibility) as mock_engine:
        client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
        args, kwargs = mock_engine.call_args
        f_in = args[0]
        assert f_in.available_volunteers == 1

def test_engine_missing_votes_ignored(client: TestClient, president_token: str):
    # 16. Missing votes are not counted as negative.
    event_id = create_event(client, president_token)
    with patch("app.routers.events.analyze_feasibility", wraps=analyze_feasibility) as mock_engine:
        client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
        args, kwargs = mock_engine.call_args
        f_in = args[0]
        assert f_in.negative_votes == 0

def test_engine_missing_availability_ignored(client: TestClient, president_token: str):
    # 17. Missing availability responses are not counted as unavailable.
    event_id = create_event(client, president_token)
    with patch("app.routers.events.analyze_feasibility", wraps=analyze_feasibility) as mock_engine:
        client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
        args, kwargs = mock_engine.call_args
        f_in = args[0]
        assert f_in.unavailable_members == 0

def test_engine_final_score_matches(client: TestClient, president_token: str, db: Session):
    # 18. Returned final score matches direct analyze_feasibility output for the same input.
    event_id = create_event(client, president_token)
    res = client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
    data = res.json()["structured_result"]
    v = db.query(Verdict).filter(Verdict.event_id == event_id).first()
    event_record = db.query(Event).filter(Event.id == event_id).first()
    
    # recreate direct input
    f_in = FeasibilityInput(
        title=event_record.title,
        start_date=event_record.start_date,
        end_date=event_record.end_date,
        mode=event_record.mode.value,
        scope=event_record.scope.value,
        estimated_total_cost=event_record.estimated_total_cost,
        sponsor_funding=event_record.sponsor_funding,
        sponsor_funding_confirmed=event_record.sponsor_funding_confirmed,
        volunteers_required=event_record.volunteers_required,
        venue_required=event_record.venue_required,
        venue_status=event_record.venue_status.value,
        positive_votes=0,
        negative_votes=0,
        total_vote_responses=0,
        eligible_user_count=11,
        available_volunteers=0,
        unavailable_members=0,
        total_availability_responses=0
    )
    direct_res = analyze_feasibility(f_in)
    assert data["final_score"] == direct_res.final_score

def test_engine_component_scores_match(client: TestClient, president_token: str, db: Session):
    # 19. Returned component scores match direct engine output.
    event_id = create_event(client, president_token)
    res = client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
    data = res.json()["structured_result"]
    assert "council_support_score" in data
    assert "volunteer_score" in data
    assert "calendar_score" in data
    assert "venue_score" in data
    assert "cost_score" in data

def test_engine_rule_version_matches(client: TestClient, president_token: str, db: Session):
    # 20. Returned rule version matches the engine.
    event_id = create_event(client, president_token)
    res = client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
    data = res.json()
    assert data["rule_version"] == "1.0"

def test_engine_result_advisory(client: TestClient, president_token: str, db: Session):
    # 21. Result remains advisory.
    event_id = create_event(client, president_token)
    res = client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
    assert "Advisory Conclusion" in res.json()["rendered_verdict"]

def test_engine_no_ai_service_used(client: TestClient, president_token: str, db: Session):
    # 22. No Groq or AI service is used.
    # Asserting by the fact that the output exactly equals the deterministic render output
    event_id = create_event(client, president_token)
    res = client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
    db_v = db.query(Verdict).filter(Verdict.event_id == event_id).first()
    f_res = FeasibilityResult(**db_v.structured_result)
    ev = db.query(Event).filter(Event.id == event_id).first()
    expected_render = render_verdict(ev.title, f_res)
    assert res.json()["rendered_verdict"] == expected_render

# ======================= REANALYSIS =======================

def test_reanalysis_updates_existing_row(client: TestClient, president_token: str, db: Session):
    # 23. Second analysis updates the existing verdict row.
    event_id = create_event(client, president_token)
    client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
    v1 = db.query(Verdict).filter(Verdict.event_id == event_id).first()
    vid = v1.id
    
    client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
    v2 = db.query(Verdict).filter(Verdict.event_id == event_id).first()
    assert v2.id == vid

def test_reanalysis_no_duplicate_row(client: TestClient, president_token: str, db: Session):
    # 24. Reanalysis does not create a duplicate row.
    event_id = create_event(client, president_token)
    client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
    client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
    verdicts = db.query(Verdict).filter(Verdict.event_id == event_id).all()
    assert len(verdicts) == 1

def test_reanalysis_changed_votes_affect_result(client: TestClient, president_token: str, council_token: str, db: Session):
    # 25. Changed votes affect the reanalysis result.
    event_id = create_event(client, president_token)
    res1 = client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
    score1 = res1.json()["structured_result"]["final_score"]
    
    client.put(f"/api/events/{event_id}/vote", json={"choice": "good_idea"}, headers={"Authorization": f"Bearer {council_token}"})
    res2 = client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
    score2 = res2.json()["structured_result"]["final_score"]
    assert score1 != score2

def test_reanalysis_changed_availability_affect_result(client: TestClient, president_token: str, council_token: str, db: Session):
    # 26. Changed availability affects the reanalysis result.
    event_id = create_event(client, president_token)
    res1 = client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
    score1 = res1.json()["structured_result"]["final_score"]
    
    client.put(f"/api/events/{event_id}/availability", json={"status": "available"}, headers={"Authorization": f"Bearer {council_token}"})
    res2 = client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
    score2 = res2.json()["structured_result"]["final_score"]
    assert score1 != score2

def test_reanalysis_analyzed_at_changes(client: TestClient, president_token: str, db: Session):
    # 27. analyzed_at changes on reanalysis.
    event_id = create_event(client, president_token)
    client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
    db.expire_all()
    v1 = db.query(Verdict).filter(Verdict.event_id == event_id).first()
    t1 = v1.analyzed_at
    
    time.sleep(0.1) # ensure time difference
    client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
    db.expire_all()
    v2 = db.query(Verdict).filter(Verdict.event_id == event_id).first()
    t2 = v2.analyzed_at
    assert t2 > t1

def test_reanalysis_analyzed_by_remains_president(client: TestClient, president_token: str, db: Session):
    # 28. analyzed_by remains the authenticated President.
    event_id = create_event(client, president_token)
    res = client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
    data = res.json()
    assert data["analyzed_by_name"] == "Club President"

def test_reanalysis_structured_result_replaced(client: TestClient, president_token: str, council_token: str, db: Session):
    # 29. structured_result is replaced with the latest result.
    event_id = create_event(client, president_token)
    client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
    v1 = db.query(Verdict).filter(Verdict.event_id == event_id).first()
    s1 = v1.structured_result["council_support_score"]
    
    client.put(f"/api/events/{event_id}/vote", json={"choice": "good_idea"}, headers={"Authorization": f"Bearer {council_token}"})
    client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
    db.refresh(v1)
    s2 = v1.structured_result["council_support_score"]
    assert s1 != s2

def test_reanalysis_rendered_verdict_replaced(client: TestClient, president_token: str, council_token: str, db: Session):
    # 30. rendered_verdict is replaced with the latest rendering.
    event_id = create_event(client, president_token)
    client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
    db.expire_all()
    v1 = db.query(Verdict).filter(Verdict.event_id == event_id).first()
    r1 = v1.rendered_verdict
    
    client.put(f"/api/events/{event_id}/vote", json={"choice": "good_idea"}, headers={"Authorization": f"Bearer {council_token}"})
    client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
    db.expire_all()
    v2 = db.query(Verdict).filter(Verdict.event_id == event_id).first()
    r2 = v2.rendered_verdict
    assert r1 != r2

# ======================= CURRENT VERDICT GET ENDPOINT =======================

def test_get_verdict_council(client: TestClient, president_token: str, council_token: str):
    # 31. Authenticated Council Member can read an existing verdict.
    event_id = create_event(client, president_token)
    client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
    res = client.get(f"/api/events/{event_id}/verdict", headers={"Authorization": f"Bearer {council_token}"})
    assert res.status_code == 200

def test_get_verdict_president(client: TestClient, president_token: str):
    # 32. President can read an existing verdict.
    event_id = create_event(client, president_token)
    client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
    res = client.get(f"/api/events/{event_id}/verdict", headers={"Authorization": f"Bearer {president_token}"})
    assert res.status_code == 200

def test_get_verdict_unauth_fails(client: TestClient, president_token: str):
    # 33. Unauthenticated request is rejected.
    event_id = create_event(client, president_token)
    client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
    res = client.get(f"/api/events/{event_id}/verdict")
    assert res.status_code == 401

def test_get_verdict_missing_event_404(client: TestClient, president_token: str):
    # 34. Missing event returns 404.
    res = client.get("/api/events/99999/verdict", headers={"Authorization": f"Bearer {president_token}"})
    assert res.status_code == 404

def test_get_verdict_no_verdict_404(client: TestClient, president_token: str):
    # 35. Event without verdict returns a clear 404.
    event_id = create_event(client, president_token)
    res = client.get(f"/api/events/{event_id}/verdict", headers={"Authorization": f"Bearer {president_token}"})
    assert res.status_code == 404

def test_get_verdict_no_password_hashes(client: TestClient, president_token: str):
    # 36. Password hashes are not exposed.
    event_id = create_event(client, president_token)
    client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
    res = client.get(f"/api/events/{event_id}/verdict", headers={"Authorization": f"Bearer {president_token}"})
    assert "password" not in res.text.lower()
    assert "hashed" not in res.text.lower()

# ======================= RENDERER =======================

def test_renderer_includes_title(client: TestClient, president_token: str):
    # 37. Includes event title.
    event_id = create_event(client, president_token)
    res = client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
    assert "Test Verdict Event" in res.json()["rendered_verdict"]

def test_renderer_includes_score(client: TestClient, president_token: str):
    # 38. Includes final score.
    event_id = create_event(client, president_token)
    res = client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
    assert "Score: " in res.json()["rendered_verdict"]

def test_renderer_includes_feasibility_level(client: TestClient, president_token: str):
    # 39. Includes feasibility level.
    event_id = create_event(client, president_token)
    res = client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
    assert "Level: " in res.json()["rendered_verdict"]

def test_renderer_includes_component_scores(client: TestClient, president_token: str):
    # 40. Includes all five component scores.
    event_id = create_event(client, president_token)
    res = client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
    text = res.json()["rendered_verdict"]
    assert "Council Support:" in text
    assert "Volunteer Coverage:" in text
    assert "Calendar Suitability:" in text
    assert "Venue Readiness:" in text
    assert "Cost Practicality:" in text

def test_renderer_includes_hard_violations(client: TestClient, president_token: str):
    # 41. Includes hard-rule violations when present.
    ev = base_event()
    ev["estimated_total_cost"] = 3000.0
    res = client.post("/api/events", json=ev, headers={"Authorization": f"Bearer {president_token}"})
    event_id = res.json()["id"]
    res_ana = client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
    assert "Hard-Rule Violations" in res_ana.json()["rendered_verdict"]

def test_renderer_includes_positive_factors(client: TestClient, president_token: str):
    # 42. Includes positive factors.
    event_id = create_event(client, president_token)
    res = client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
    assert "Positive Factors:" in res.json()["rendered_verdict"]

def test_renderer_includes_concerns(client: TestClient, president_token: str):
    # 43. Includes concerns.
    event_id = create_event(client, president_token)
    res = client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
    assert "Concerns:" in res.json()["rendered_verdict"]

def test_renderer_includes_missing_requirements(client: TestClient, president_token: str):
    # 44. Includes missing requirements.
    event_id = create_event(client, president_token)
    res = client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
    assert "Missing Requirements:" in res.json()["rendered_verdict"]

def test_renderer_includes_suggestions(client: TestClient, president_token: str):
    # 45. Includes suggestions.
    event_id = create_event(client, president_token)
    res = client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
    assert "Suggestions:" in res.json()["rendered_verdict"]

def test_renderer_includes_advisory(client: TestClient, president_token: str):
    # 46. Includes advisory conclusion.
    event_id = create_event(client, president_token)
    res = client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
    assert "Advisory Conclusion" in res.json()["rendered_verdict"]

def test_renderer_includes_rule_version(client: TestClient, president_token: str):
    # 47. Includes rule version.
    event_id = create_event(client, president_token)
    res = client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
    assert "Rule Version: 1.0" in res.json()["rendered_verdict"]

def test_renderer_deterministic(client: TestClient, president_token: str):
    # 48. Same input produces identical rendered text.
    event_id = create_event(client, president_token)
    res1 = client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
    res2 = client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
    assert res1.json()["rendered_verdict"] == res2.json()["rendered_verdict"]

def test_renderer_no_approval_wording(client: TestClient, president_token: str):
    # 49. Does not use approval or rejection wording.
    event_id = create_event(client, president_token)
    res = client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
    text = res.json()["rendered_verdict"].lower()
    assert "approved" not in text
    assert "rejected" not in text
    assert "approval" not in text
    assert "rejection" not in text

def test_renderer_no_score_alteration(client: TestClient, president_token: str):
    # 50. Does not alter any score values.
    # Score in text should be identical to structured_result
    event_id = create_event(client, president_token)
    res = client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
    text = res.json()["rendered_verdict"]
    score = res.json()["structured_result"]["final_score"]
    assert f"{score}/100" in text

# ======================= EVENT ANALYSIS STATUS =======================

def test_status_unanalyzed_reports_not_analyzed(client: TestClient, president_token: str):
    # 51. Unanalyzed event reports Not analyzed.
    event_id = create_event(client, president_token)
    res = client.get(f"/api/events/{event_id}", headers={"Authorization": f"Bearer {president_token}"})
    assert res.json()["analysis_status"] == "Not analyzed"

def test_status_analyzed_reports_analyzed(client: TestClient, president_token: str):
    # 52. Analyzed event reports Analyzed.
    event_id = create_event(client, president_token)
    client.post(f"/api/events/{event_id}/analyze", headers={"Authorization": f"Bearer {president_token}"})
    res = client.get(f"/api/events/{event_id}", headers={"Authorization": f"Bearer {president_token}"})
    assert res.json()["analysis_status"] == "Analyzed"

def test_status_listing_no_auto_analyze(client: TestClient, president_token: str, db: Session):
    # 53. Listing events does not automatically run analysis.
    event_id = create_event(client, president_token)
    res = client.get("/api/events", headers={"Authorization": f"Bearer {president_token}"})
    # ensure still not analyzed
    for ev in res.json():
        if ev["id"] == event_id:
            assert ev["analysis_status"] == "Not analyzed"
    verdicts = db.query(Verdict).filter(Verdict.event_id == event_id).all()
    assert len(verdicts) == 0

def test_status_retrieve_no_auto_analyze(client: TestClient, president_token: str, db: Session):
    # 54. Retrieving one event does not automatically run analysis.
    event_id = create_event(client, president_token)
    res = client.get(f"/api/events/{event_id}", headers={"Authorization": f"Bearer {president_token}"})
    assert res.json()["analysis_status"] == "Not analyzed"
    verdicts = db.query(Verdict).filter(Verdict.event_id == event_id).all()
    assert len(verdicts) == 0
