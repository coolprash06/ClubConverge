import pytest
from fastapi.testclient import TestClient
from app.main import app



@pytest.fixture
def member_token(client):
    response = client.post("/api/auth/login", json={"member_id": "MTC001", "password": "demo_password_member"})
    return response.json()["access_token"]

@pytest.fixture
def president_token(client):
    response = client.post("/api/auth/login", json={"member_id": "PRESIDENT001", "password": "demo_password_president"})
    return response.json()["access_token"]

def base_event():
    return {
        "title": "Test Event",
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
        "volunteers_required": 0,
        "venue_required": False,
        "venue_status": "not_applicable",
        "expected_capacity": 50,
        "equipment_required": "None",
        "notes": ""
    }

def test_member_can_create_event(client, member_token):
    headers = {"Authorization": f"Bearer {member_token}"}
    response = client.post("/api/events", json=base_event(), headers=headers)
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Test Event"
    assert data["creator"]["member_id"] == "MTC001"
    assert data["duration_display"] == "One day"

def test_president_can_create_event(client, president_token):
    headers = {"Authorization": f"Bearer {president_token}"}
    response = client.post("/api/events", json=base_event(), headers=headers)
    assert response.status_code == 201
    assert response.json()["creator"]["member_id"] == "PRESIDENT001"

def test_unauth_cannot_create_event(client):
    response = client.post("/api/events", json=base_event())
    assert response.status_code == 401

def test_created_by_from_token(client, member_token):
    # Attempt to inject a different user ID
    payload = base_event()
    payload["created_by"] = 999 
    headers = {"Authorization": f"Bearer {member_token}"}
    response = client.post("/api/events", json=payload, headers=headers)
    assert response.status_code == 201
    assert response.json()["creator"]["member_id"] == "MTC001"

def test_get_events(client, member_token):
    headers = {"Authorization": f"Bearer {member_token}"}
    client.post("/api/events", json=base_event(), headers=headers)
    response = client.get("/api/events", headers=headers)
    assert response.status_code == 200
    assert len(response.json()) >= 1

def test_get_event_by_id(client, member_token):
    headers = {"Authorization": f"Bearer {member_token}"}
    create_resp = client.post("/api/events", json=base_event(), headers=headers)
    event_id = create_resp.json()["id"]
    
    get_resp = client.get(f"/api/events/{event_id}", headers=headers)
    assert get_resp.status_code == 200
    assert get_resp.json()["id"] == event_id

def test_get_unknown_event(client, member_token):
    headers = {"Authorization": f"Bearer {member_token}"}
    response = client.get("/api/events/999999", headers=headers)
    assert response.status_code == 404

def test_one_day_duration(client, member_token):
    payload = base_event()
    payload["start_date"] = "2026-08-01"
    payload["end_date"] = "2026-08-01"
    headers = {"Authorization": f"Bearer {member_token}"}
    resp = client.post("/api/events", json=payload, headers=headers)
    assert resp.json()["duration_display"] == "One day"

def test_two_day_duration(client, member_token):
    payload = base_event()
    payload["start_date"] = "2026-08-01"
    payload["end_date"] = "2026-08-02"
    headers = {"Authorization": f"Bearer {member_token}"}
    resp = client.post("/api/events", json=payload, headers=headers)
    assert resp.json()["duration_display"] == "Two days"

def test_event_longer_than_two_days_rejected(client, member_token):
    payload = base_event()
    payload["start_date"] = "2026-08-01"
    payload["end_date"] = "2026-08-03"
    headers = {"Authorization": f"Bearer {member_token}"}
    resp = client.post("/api/events", json=payload, headers=headers)
    assert resp.status_code == 422

def test_end_date_before_start_date_rejected(client, member_token):
    payload = base_event()
    payload["start_date"] = "2026-08-02"
    payload["end_date"] = "2026-08-01"
    headers = {"Authorization": f"Bearer {member_token}"}
    resp = client.post("/api/events", json=payload, headers=headers)
    assert resp.status_code == 422

def test_negative_cost_rejected(client, member_token):
    payload = base_event()
    payload["estimated_total_cost"] = -100
    headers = {"Authorization": f"Bearer {member_token}"}
    resp = client.post("/api/events", json=payload, headers=headers)
    assert resp.status_code == 422

def test_sponsor_name_required_when_yes(client, member_token):
    payload = base_event()
    payload["sponsor_status"] = True
    payload["sponsor_name"] = ""
    headers = {"Authorization": f"Bearer {member_token}"}
    resp = client.post("/api/events", json=payload, headers=headers)
    assert resp.status_code == 422

def test_sponsor_cleared_when_no(client, member_token):
    payload = base_event()
    payload["sponsor_status"] = False
    payload["sponsor_name"] = "Google"
    payload["sponsor_funding"] = 500
    payload["sponsor_funding_confirmed"] = True
    headers = {"Authorization": f"Bearer {member_token}"}
    resp = client.post("/api/events", json=payload, headers=headers)
    assert resp.status_code == 201
    assert resp.json()["sponsor_name"] is None
    assert resp.json()["sponsor_funding"] == 0.0
    assert resp.json()["sponsor_funding_confirmed"] is False

def test_sponsor_funding_exceeds_total(client, member_token):
    payload = base_event()
    payload["estimated_total_cost"] = 1000.0
    payload["sponsor_status"] = True
    payload["sponsor_name"] = "Google"
    payload["sponsor_funding"] = 1500.0
    headers = {"Authorization": f"Bearer {member_token}"}
    resp = client.post("/api/events", json=payload, headers=headers)
    assert resp.status_code == 422

def test_confirmed_sponsor_reduces_net_cost(client, member_token):
    payload = base_event()
    payload["estimated_total_cost"] = 1000.0
    payload["sponsor_status"] = True
    payload["sponsor_name"] = "Google"
    payload["sponsor_funding"] = 400.0
    payload["sponsor_funding_confirmed"] = True
    headers = {"Authorization": f"Bearer {member_token}"}
    resp = client.post("/api/events", json=payload, headers=headers)
    assert resp.json()["net_club_cost"] == 600.0

def test_unconfirmed_sponsor_does_not_reduce_net_cost(client, member_token):
    payload = base_event()
    payload["estimated_total_cost"] = 1000.0
    payload["sponsor_status"] = True
    payload["sponsor_name"] = "Google"
    payload["sponsor_funding"] = 400.0
    payload["sponsor_funding_confirmed"] = False
    headers = {"Authorization": f"Bearer {member_token}"}
    resp = client.post("/api/events", json=payload, headers=headers)
    assert resp.json()["net_club_cost"] == 1000.0

def test_offline_zero_volunteers_rejected(client, member_token):
    payload = base_event()
    payload["mode"] = "offline"
    payload["venue_status"] = "confirmed"
    payload["volunteers_required"] = 0
    headers = {"Authorization": f"Bearer {member_token}"}
    resp = client.post("/api/events", json=payload, headers=headers)
    assert resp.status_code == 422

def test_online_zero_volunteers_accepted(client, member_token):
    payload = base_event()
    payload["mode"] = "online"
    payload["volunteers_required"] = 0
    headers = {"Authorization": f"Bearer {member_token}"}
    resp = client.post("/api/events", json=payload, headers=headers)
    assert resp.status_code == 201

def test_online_automatically_no_venue(client, member_token):
    payload = base_event()
    payload["mode"] = "online"
    payload["venue_required"] = True # Will be overwritten
    payload["venue_status"] = "confirmed" # Will be overwritten
    headers = {"Authorization": f"Bearer {member_token}"}
    resp = client.post("/api/events", json=payload, headers=headers)
    assert resp.status_code == 201
    assert resp.json()["venue_required"] is False
    assert resp.json()["venue_status"] == "not_applicable"

def test_offline_requires_valid_venue(client, member_token):
    payload = base_event()
    payload["mode"] = "offline"
    payload["venue_status"] = "not_applicable"
    payload["volunteers_required"] = 2
    headers = {"Authorization": f"Bearer {member_token}"}
    resp = client.post("/api/events", json=payload, headers=headers)
    assert resp.status_code == 422

def test_passwords_never_exposed(client, member_token):
    headers = {"Authorization": f"Bearer {member_token}"}
    resp = client.post("/api/events", json=base_event(), headers=headers)
    assert "password" not in str(resp.json())
    assert "password_hash" not in str(resp.json())
