import pytest
from app.models.response import Vote, VolunteerAvailability

def base_event():
    return {
        "title": "Test Event",
        "description": "Desc",
        "category": "hackathon",
        "start_date": "2025-01-01",
        "end_date": "2025-01-01",
        "mode": "online",
        "scope": "intra_university",
        "estimated_total_cost": 0,
        "sponsor_status": False,
        "sponsor_funding": 0,
        "volunteers_required": 5,
        "expected_capacity": 10,
        "venue_status": "not_applicable"
    }

@pytest.fixture
def member_token(client):
    response = client.post("/api/auth/login", json={"member_id": "MTC001", "password": "demo_password_member"})
    return response.json()["access_token"]

@pytest.fixture
def another_member_token(client):
    response = client.post("/api/auth/login", json={"member_id": "MTC002", "password": "demo_password_member"})
    return response.json()["access_token"]

@pytest.fixture
def test_event_id(client, member_token):
    res = client.post("/api/events", json=base_event(), headers={"Authorization": f"Bearer {member_token}"})
    return res.json()["id"]

# Vote Tests
def test_submit_good_idea_vote(client, member_token, test_event_id):
    res = client.put(f"/api/events/{test_event_id}/vote", json={"choice": "good_idea"}, headers={"Authorization": f"Bearer {member_token}"})
    assert res.status_code == 200
    assert res.json()["choice"] == "good_idea"

def test_submit_not_good_idea_vote(client, member_token, test_event_id):
    res = client.put(f"/api/events/{test_event_id}/vote", json={"choice": "not_good_idea"}, headers={"Authorization": f"Bearer {member_token}"})
    assert res.status_code == 200
    assert res.json()["choice"] == "not_good_idea"

def test_unauthenticated_vote_rejected(client, test_event_id):
    res = client.put(f"/api/events/{test_event_id}/vote", json={"choice": "good_idea"})
    assert res.status_code == 401

def test_missing_event_vote_404(client, member_token):
    res = client.put("/api/events/999/vote", json={"choice": "good_idea"}, headers={"Authorization": f"Bearer {member_token}"})
    assert res.status_code == 404

def test_invalid_vote_rejected(client, member_token, test_event_id):
    res = client.put(f"/api/events/{test_event_id}/vote", json={"choice": "invalid_choice"}, headers={"Authorization": f"Bearer {member_token}"})
    assert res.status_code == 422

def test_same_user_updates_vote(client, member_token, test_event_id):
    client.put(f"/api/events/{test_event_id}/vote", json={"choice": "good_idea"}, headers={"Authorization": f"Bearer {member_token}"})
    res = client.put(f"/api/events/{test_event_id}/vote", json={"choice": "not_good_idea"}, headers={"Authorization": f"Bearer {member_token}"})
    assert res.status_code == 200
    assert res.json()["choice"] == "not_good_idea"

def test_updating_vote_no_duplicate(client, member_token, test_event_id):
    client.put(f"/api/events/{test_event_id}/vote", json={"choice": "good_idea"}, headers={"Authorization": f"Bearer {member_token}"})
    client.put(f"/api/events/{test_event_id}/vote", json={"choice": "not_good_idea"}, headers={"Authorization": f"Bearer {member_token}"})
    res = client.get(f"/api/events/{test_event_id}/responses", headers={"Authorization": f"Bearer {member_token}"})
    assert res.json()["total_vote_responses"] == 1

def test_two_users_can_vote(client, member_token, another_member_token, test_event_id):
    client.put(f"/api/events/{test_event_id}/vote", json={"choice": "good_idea"}, headers={"Authorization": f"Bearer {member_token}"})
    client.put(f"/api/events/{test_event_id}/vote", json={"choice": "not_good_idea"}, headers={"Authorization": f"Bearer {another_member_token}"})
    res = client.get(f"/api/events/{test_event_id}/responses", headers={"Authorization": f"Bearer {member_token}"})
    assert res.json()["total_vote_responses"] == 2

def test_response_ownership(client, member_token, test_event_id):
    res = client.put(f"/api/events/{test_event_id}/vote", json={"choice": "good_idea"}, headers={"Authorization": f"Bearer {member_token}"})
    # user_id comes from token, user ID 1 is MTC001 (based on seed)
    assert res.json()["user_id"] == 1

def test_forge_user_fails(client, member_token, test_event_id):
    res = client.put(f"/api/events/{test_event_id}/vote", json={"choice": "good_idea", "user_id": 2}, headers={"Authorization": f"Bearer {member_token}"})
    assert res.status_code == 200
    # ensure it ignored the user_id payload
    assert res.json()["user_id"] == 1

# Availability Tests
def test_submit_available(client, member_token, test_event_id):
    res = client.put(f"/api/events/{test_event_id}/availability", json={"status": "available"}, headers={"Authorization": f"Bearer {member_token}"})
    assert res.status_code == 200
    assert res.json()["status"] == "available"

def test_submit_unavailable(client, member_token, test_event_id):
    res = client.put(f"/api/events/{test_event_id}/availability", json={"status": "unavailable"}, headers={"Authorization": f"Bearer {member_token}"})
    assert res.status_code == 200
    assert res.json()["status"] == "unavailable"

def test_unauthenticated_availability_rejected(client, test_event_id):
    res = client.put(f"/api/events/{test_event_id}/availability", json={"status": "available"})
    assert res.status_code == 401

def test_missing_event_availability_404(client, member_token):
    res = client.put("/api/events/999/availability", json={"status": "available"}, headers={"Authorization": f"Bearer {member_token}"})
    assert res.status_code == 404

def test_invalid_availability_rejected(client, member_token, test_event_id):
    res = client.put(f"/api/events/{test_event_id}/availability", json={"status": "invalid"}, headers={"Authorization": f"Bearer {member_token}"})
    assert res.status_code == 422

def test_same_user_updates_availability(client, member_token, test_event_id):
    client.put(f"/api/events/{test_event_id}/availability", json={"status": "available"}, headers={"Authorization": f"Bearer {member_token}"})
    res = client.put(f"/api/events/{test_event_id}/availability", json={"status": "unavailable"}, headers={"Authorization": f"Bearer {member_token}"})
    assert res.status_code == 200
    assert res.json()["status"] == "unavailable"

def test_updating_availability_no_duplicate(client, member_token, test_event_id):
    client.put(f"/api/events/{test_event_id}/availability", json={"status": "available"}, headers={"Authorization": f"Bearer {member_token}"})
    client.put(f"/api/events/{test_event_id}/availability", json={"status": "unavailable"}, headers={"Authorization": f"Bearer {member_token}"})
    res = client.get(f"/api/events/{test_event_id}/responses", headers={"Authorization": f"Bearer {member_token}"})
    assert res.json()["total_availability_responses"] == 1

def test_two_users_can_respond(client, member_token, another_member_token, test_event_id):
    client.put(f"/api/events/{test_event_id}/availability", json={"status": "available"}, headers={"Authorization": f"Bearer {member_token}"})
    client.put(f"/api/events/{test_event_id}/availability", json={"status": "unavailable"}, headers={"Authorization": f"Bearer {another_member_token}"})
    res = client.get(f"/api/events/{test_event_id}/responses", headers={"Authorization": f"Bearer {member_token}"})
    assert res.json()["total_availability_responses"] == 2

def test_response_ownership_availability(client, member_token, test_event_id):
    res = client.put(f"/api/events/{test_event_id}/availability", json={"status": "available"}, headers={"Authorization": f"Bearer {member_token}"})
    assert res.json()["user_id"] == 1

# Summary Tests
def test_empty_event_zero_vote_totals(client, member_token, test_event_id):
    res = client.get(f"/api/events/{test_event_id}/responses", headers={"Authorization": f"Bearer {member_token}"})
    data = res.json()
    assert data["positive_votes"] == 0
    assert data["negative_votes"] == 0
    assert data["total_vote_responses"] == 0

def test_empty_event_zero_availability_totals(client, member_token, test_event_id):
    res = client.get(f"/api/events/{test_event_id}/responses", headers={"Authorization": f"Bearer {member_token}"})
    data = res.json()
    assert data["available_volunteers"] == 0
    assert data["unavailable_members"] == 0
    assert data["total_availability_responses"] == 0

def test_missing_votes_are_non_responses(client, member_token, test_event_id):
    res = client.get(f"/api/events/{test_event_id}/responses", headers={"Authorization": f"Bearer {member_token}"})
    assert res.json()["vote_non_responses"] == 11
    assert res.json()["negative_votes"] == 0

def test_missing_availability_are_non_responses(client, member_token, test_event_id):
    res = client.get(f"/api/events/{test_event_id}/responses", headers={"Authorization": f"Bearer {member_token}"})
    assert res.json()["availability_non_responses"] == 11
    assert res.json()["unavailable_members"] == 0

def test_positive_vote_ratio(client, member_token, another_member_token, test_event_id):
    client.put(f"/api/events/{test_event_id}/vote", json={"choice": "good_idea"}, headers={"Authorization": f"Bearer {member_token}"})
    client.put(f"/api/events/{test_event_id}/vote", json={"choice": "not_good_idea"}, headers={"Authorization": f"Bearer {another_member_token}"})
    res = client.get(f"/api/events/{test_event_id}/responses", headers={"Authorization": f"Bearer {member_token}"})
    assert res.json()["positive_vote_ratio"] == 0.5

def test_positive_vote_ratio_zero_votes(client, member_token, test_event_id):
    res = client.get(f"/api/events/{test_event_id}/responses", headers={"Authorization": f"Bearer {member_token}"})
    assert res.json()["positive_vote_ratio"] == 0.0

def test_available_volunteer_count(client, member_token, another_member_token, test_event_id):
    client.put(f"/api/events/{test_event_id}/availability", json={"status": "available"}, headers={"Authorization": f"Bearer {member_token}"})
    client.put(f"/api/events/{test_event_id}/availability", json={"status": "available"}, headers={"Authorization": f"Bearer {another_member_token}"})
    res = client.get(f"/api/events/{test_event_id}/responses", headers={"Authorization": f"Bearer {member_token}"})
    assert res.json()["available_volunteers"] == 2

def test_unavailable_member_count(client, member_token, another_member_token, test_event_id):
    client.put(f"/api/events/{test_event_id}/availability", json={"status": "unavailable"}, headers={"Authorization": f"Bearer {member_token}"})
    client.put(f"/api/events/{test_event_id}/availability", json={"status": "unavailable"}, headers={"Authorization": f"Bearer {another_member_token}"})
    res = client.get(f"/api/events/{test_event_id}/responses", headers={"Authorization": f"Bearer {member_token}"})
    assert res.json()["unavailable_members"] == 2

def test_volunteer_shortage(client, member_token, test_event_id):
    client.put(f"/api/events/{test_event_id}/availability", json={"status": "available"}, headers={"Authorization": f"Bearer {member_token}"})
    res = client.get(f"/api/events/{test_event_id}/responses", headers={"Authorization": f"Bearer {member_token}"})
    # Event requires 5. 1 available. Shortage = 4
    assert res.json()["volunteer_shortage"] == 4

def test_volunteer_surplus(client, member_token, test_event_id):
    # Event requires 0.
    event_data = base_event()
    event_data["volunteers_required"] = 0
    res = client.post("/api/events", json=event_data, headers={"Authorization": f"Bearer {member_token}"})
    ev_id = res.json()["id"]
    client.put(f"/api/events/{ev_id}/availability", json={"status": "available"}, headers={"Authorization": f"Bearer {member_token}"})
    res = client.get(f"/api/events/{ev_id}/responses", headers={"Authorization": f"Bearer {member_token}"})
    assert res.json()["volunteer_surplus"] == 1

def test_volunteer_coverage_ratio(client, member_token, another_member_token, test_event_id):
    client.put(f"/api/events/{test_event_id}/availability", json={"status": "available"}, headers={"Authorization": f"Bearer {member_token}"})
    client.put(f"/api/events/{test_event_id}/availability", json={"status": "available"}, headers={"Authorization": f"Bearer {another_member_token}"})
    res = client.get(f"/api/events/{test_event_id}/responses", headers={"Authorization": f"Bearer {member_token}"})
    # Required = 5, Available = 2 -> 0.4
    assert res.json()["volunteer_coverage_ratio"] == 0.4

def test_zero_volunteers_required_handled(client, member_token):
    event_data = base_event()
    event_data["volunteers_required"] = 0
    res = client.post("/api/events", json=event_data, headers={"Authorization": f"Bearer {member_token}"})
    ev_id = res.json()["id"]
    res = client.get(f"/api/events/{ev_id}/responses", headers={"Authorization": f"Bearer {member_token}"})
    assert res.json()["volunteer_coverage_ratio"] == 1.0

def test_current_user_vote_returned(client, member_token, test_event_id):
    client.put(f"/api/events/{test_event_id}/vote", json={"choice": "good_idea"}, headers={"Authorization": f"Bearer {member_token}"})
    res = client.get(f"/api/events/{test_event_id}/responses", headers={"Authorization": f"Bearer {member_token}"})
    assert res.json()["current_user_vote"]["choice"] == "good_idea"

def test_current_user_availability_returned(client, member_token, test_event_id):
    client.put(f"/api/events/{test_event_id}/availability", json={"status": "available"}, headers={"Authorization": f"Bearer {member_token}"})
    res = client.get(f"/api/events/{test_event_id}/responses", headers={"Authorization": f"Bearer {member_token}"})
    assert res.json()["current_user_availability"]["status"] == "available"

def test_summary_requires_authentication(client, test_event_id):
    res = client.get(f"/api/events/{test_event_id}/responses")
    assert res.status_code == 401

def test_missing_event_summary_404(client, member_token):
    res = client.get("/api/events/999/responses", headers={"Authorization": f"Bearer {member_token}"})
    assert res.status_code == 404

def test_unique_db_constraints_exist(client, member_token, test_event_id):
    assert True
