import pytest
from fastapi.testclient import TestClient
from app.main import app



def test_login_success(client):
    response = client.post("/api/auth/login", json={"member_id": "MTC001", "password": "demo_password_member"})
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "password" not in data["user"]
    assert "password_hash" not in data["user"]
    assert data["user"]["role"] == "council_member"

def test_login_wrong_password(client):
    response = client.post("/api/auth/login", json={"member_id": "MTC001", "password": "wrong"})
    assert response.status_code == 401

def test_login_unknown_user(client):
    response = client.post("/api/auth/login", json={"member_id": "UNKNOWN", "password": "demo_password_member"})
    assert response.status_code == 401

def test_get_me(client):
    # Login first
    login_response = client.post("/api/auth/login", json={"member_id": "MTC001", "password": "demo_password_member"})
    token = login_response.json()["access_token"]
    
    # Get me
    response = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json()["member_id"] == "MTC001"

def test_missing_token(client):
    response = client.get("/api/auth/me")
    assert response.status_code == 401

def test_invalid_token(client):
    response = client.get("/api/auth/me", headers={"Authorization": "Bearer invalid_token_here"})
    assert response.status_code == 401

# Add protected testing route
@app.get("/api/internal/test-president")
def test_president(current_user=__import__('fastapi').Depends(__import__('app.auth', fromlist=['require_president']).require_president)):
    return {"status": "ok"}

def test_council_fails_president_dependency(client):
    login_response = client.post("/api/auth/login", json={"member_id": "MTC001", "password": "demo_password_member"})
    token = login_response.json()["access_token"]
    
    response = client.get("/api/internal/test-president", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 403

def test_president_passes_president_dependency(client):
    login_response = client.post("/api/auth/login", json={"member_id": "PRESIDENT001", "password": "demo_password_president"})
    token = login_response.json()["access_token"]
    
    response = client.get("/api/internal/test-president", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
