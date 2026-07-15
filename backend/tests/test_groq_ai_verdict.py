import pytest
from unittest.mock import patch, MagicMock
from app.services.groq_ai_verdict import generate_ai_verdict, validate_ai_verdict
from app.config import settings
from groq import APIError, APITimeoutError, APIConnectionError, RateLimitError
import httpx
from fastapi.testclient import TestClient
from app.main import app
from app.database import get_db, Base
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.models.event import Event, EventCategory, EventMode, EventScope, VenueStatus
from app.models.user import User
from app.models.response import Vote, VoteChoice, VolunteerAvailability, AvailabilityStatus
from app.models.verdict import Verdict
from datetime import date
from httpx import Request, Response

# Setup temporary DB for integration tests
SQLALCHEMY_DATABASE_URL = "sqlite:///./test_groq.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)

@pytest.fixture(scope="module", autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    from app.services.password_service import get_password_hash
    # Add a president and council member
    pres = User(id=1, member_id="PRES1", role="president", full_name="Pres", password_hash=get_password_hash("pass"))
    council = User(id=2, member_id="MEMBER1", role="council_member", full_name="Mem", password_hash=get_password_hash("pass"))
    db.add(pres)
    db.add(council)
    db.commit()
    yield
    Base.metadata.drop_all(bind=engine)

@pytest.fixture
def mock_event():
    db = TestingSessionLocal()
    e = Event(
        title="Test Event",
        description="Desc",
        category=EventCategory.technical if hasattr(EventCategory, "technical") else list(EventCategory)[0],
        start_date=date(2025, 1, 1),
        end_date=date(2025, 1, 2),
        mode=EventMode.offline,
        scope=EventScope.inter_university if hasattr(EventScope, "inter_university") else list(EventScope)[0],
        estimated_total_cost=1000,
        sponsor_funding=0,
        sponsor_funding_confirmed=False,
        volunteers_required=2,
        venue_required=True,
        venue_status=VenueStatus.available_not_reserved,
        expected_capacity=50,
        equipment_required="none",
        created_by=2
    )
    db.add(e)
    db.commit()
    db.refresh(e)
    # Add votes and availability
    v1 = Vote(event_id=e.id, user_id=2, choice=VoteChoice.good_idea)
    a1 = VolunteerAvailability(event_id=e.id, user_id=2, status=AvailabilityStatus.available)
    db.add(v1)
    db.add(a1)
    db.commit()
    return e.id

@pytest.fixture
def dummy_result():
    return {
        "final_score": 67.86,
        "feasibility_level": "Feasible",
        "council_support_score": 25.0,
        "volunteer_score": 25.0,
        "calendar_score": 20.0,
        "venue_score": 15.0,
        "cost_score": 15.0,
        "hard_rule_violations": [],
        "positive_factors": ["Great"],
        "concerns": [],
        "missing_requirements": [],
        "suggestions": [],
        "advisory_conclusion": "Looks good.",
        "rule_version": "1.0"
    }

class TestGroqConfigurationAndValidation:
    
    @patch("app.services.groq_ai_verdict.Groq")
    def test_disabled_returns_disabled_and_no_text(self, MockGroq, dummy_result):
        # 1, 2, 3
        settings.GROQ_ENABLED = False
        text, status = generate_ai_verdict("Test", dummy_result)
        assert status == "disabled"
        assert text is None
        MockGroq.assert_not_called()

    @patch("app.services.groq_ai_verdict.Groq")
    def test_missing_api_key_returns_unavailable(self, MockGroq, dummy_result):
        # 4, 5
        settings.GROQ_ENABLED = True
        settings.GROQ_API_KEY = ""
        text, status = generate_ai_verdict("Test", dummy_result)
        assert status == "unavailable"
        assert text is None
        MockGroq.assert_not_called()

    @patch("app.services.groq_ai_verdict.Groq")
    def test_configured_model_and_timeout(self, MockGroq, dummy_result):
        # 6, 7, 8
        settings.GROQ_ENABLED = True
        settings.GROQ_API_KEY = "dummy"
        settings.GROQ_MODEL = "test-model"
        settings.GROQ_TIMEOUT_SECONDS = 42
        
        mock_client = MagicMock()
        MockGroq.return_value = mock_client
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content="Valid Test Event text with Feasible and 67.86"))]
        mock_client.chat.completions.create.return_value = mock_response
        
        generate_ai_verdict("Test Event", dummy_result)
        
        MockGroq.assert_called_with(api_key="dummy", timeout=42)
        call_args = mock_client.chat.completions.create.call_args[1]
        assert call_args["model"] == "test-model"

    def test_validation_success(self, dummy_result):
        # 9, 10, 11, 12, 13, 14
        valid_text = "This Test Event is Feasible. The score is 67.86. I advise caution."
        assert validate_ai_verdict(valid_text, "Test Event", dummy_result) is True
        
    def test_validation_empty_or_malformed(self, dummy_result):
        # 19, 26
        assert validate_ai_verdict("", "Test Event", dummy_result) is False
        assert validate_ai_verdict("   ", "Test Event", dummy_result) is False
        assert validate_ai_verdict("A" * 3001, "Test Event", dummy_result) is False

    def test_validation_missing_title(self, dummy_result):
        # 20
        assert validate_ai_verdict("The event is Feasible. Score is 67.86.", "Test Event", dummy_result) is False

    def test_validation_missing_score(self, dummy_result):
        # 21
        assert validate_ai_verdict("The Test Event is Feasible. The score is 10.", "Test Event", dummy_result) is False

    def test_validation_missing_level(self, dummy_result):
        # 22
        assert validate_ai_verdict("The Test Event is great. The score is 67.86.", "Test Event", dummy_result) is False

    def test_semantic_validation_not_feasible(self, dummy_result):
        dummy_result['feasibility_level'] = "Not feasible in current form"
        dummy_result['final_score'] = 39.0
        
        # Accepted:
        assert validate_ai_verdict("The Test Event is not feasible in current form. Score: 39.0.", "Test Event", dummy_result) is True
        assert validate_ai_verdict("The Test Event is not feasible in its current form. Score 39.0.", "Test Event", dummy_result) is True
        assert validate_ai_verdict("TEST EVENT: NOT FEASIBLE! Score: 39.0", "Test Event", dummy_result) is True
        
        # Rejected:
        # 1. Missing "not feasible"
        assert validate_ai_verdict("The Test Event is feasible. Score: 39.0.", "Test Event", dummy_result) is False
        # 2. Contradiction
        assert validate_ai_verdict("The Test Event is not feasible in current form but it is highly feasible. Score: 39.0", "Test Event", dummy_result) is False
        # 3. Recommended for approval
        assert validate_ai_verdict("The Test Event is not feasible in current form. Score: 39.0. It is recommended for approval.", "Test Event", dummy_result) is False
    def test_validation_official_approval(self, dummy_result):
        # 23
        assert validate_ai_verdict("The Test Event is Feasible. 67.86. It is officially approved.", "Test Event", dummy_result) is False

    def test_validation_official_rejection(self, dummy_result):
        # 24
        assert validate_ai_verdict("The Test Event is Feasible. 67.86. It is officially rejected.", "Test Event", dummy_result) is False

    def test_validation_hard_rule_contradiction(self, dummy_result):
        # 25
        dummy_result['hard_rule_violations'] = ["Exam period"]
        assert validate_ai_verdict("Test Event Feasible 67.86. No hard rule violations found.", "Test Event", dummy_result) is False

class TestGroqSDKFailures:
    @patch("app.services.groq_ai_verdict.Groq")
    def test_authentication_failure(self, MockGroq, dummy_result):
        # 27
        settings.GROQ_ENABLED = True
        settings.GROQ_API_KEY = "dummy"
        req = Request("GET", "http://test")
        res = Response(401, request=req)
        MockGroq.side_effect = APIError("Auth", request=req, body=None)
        text, status = generate_ai_verdict("Test", dummy_result)
        assert status == "unavailable"

    @patch("app.services.groq_ai_verdict.Groq")
    def test_rate_limit(self, MockGroq, dummy_result):
        # 28
        settings.GROQ_ENABLED = True
        settings.GROQ_API_KEY = "dummy"
        req = Request("GET", "http://test")
        res = Response(429, request=req)
        MockGroq.side_effect = RateLimitError("Rate", response=res, body=None)
        text, status = generate_ai_verdict("Test", dummy_result)
        assert status == "unavailable"

    @patch("app.services.groq_ai_verdict.Groq")
    def test_timeout(self, MockGroq, dummy_result):
        # 29
        settings.GROQ_ENABLED = True
        settings.GROQ_API_KEY = "dummy"
        req = Request("GET", "http://test")
        MockGroq.side_effect = APITimeoutError(request=req)
        text, status = generate_ai_verdict("Test", dummy_result)
        assert status == "unavailable"

    @patch("app.services.groq_ai_verdict.Groq")
    def test_connection_error(self, MockGroq, dummy_result):
        # 30
        settings.GROQ_ENABLED = True
        settings.GROQ_API_KEY = "dummy"
        req = Request("GET", "http://test")
        MockGroq.side_effect = APIConnectionError(request=req, message="Err")
        text, status = generate_ai_verdict("Test", dummy_result)
        assert status == "unavailable"

    @patch("app.services.groq_ai_verdict.Groq")
    def test_malformed_response(self, MockGroq, dummy_result):
        # 31
        settings.GROQ_ENABLED = True
        settings.GROQ_API_KEY = "dummy"
        mock_client = MagicMock()
        MockGroq.return_value = mock_client
        mock_client.chat.completions.create.return_value = MagicMock(choices=[])
        text, status = generate_ai_verdict("Test", dummy_result)
        assert status == "unavailable"

    @patch("app.services.groq_ai_verdict.Groq")
    def test_generic_exception(self, MockGroq, dummy_result):
        # 32
        settings.GROQ_ENABLED = True
        settings.GROQ_API_KEY = "dummy"
        MockGroq.side_effect = Exception("Boom")
        text, status = generate_ai_verdict("Test", dummy_result)
        assert status == "unavailable"


class TestIntegration:
    def login(self, username, password):
        res = client.post("/api/auth/login", json={"member_id": username, "password": password})
        return res.json()["access_token"]

    @patch("app.routers.events.generate_ai_verdict")
    def test_analyze_integration_success(self, mock_generate, mock_event):
        # 34, 35, 37, 42, 43
        mock_generate.return_value = ("Test Event is Feasible 67.86", "generated")
        token = self.login("PRES1", "pass")
        res = client.post(f"/api/events/{mock_event}/analyze", headers={"Authorization": f"Bearer {token}"})
        assert res.status_code == 200
        data = res.json()
        assert "structured_result" in data
        assert data["ai_verdict"] == "Test Event is Feasible 67.86"
        assert data["ai_verdict_status"] == "generated"
        mock_generate.assert_called_once()
        
    @patch("app.routers.events.generate_ai_verdict")
    def test_analyze_integration_failure_keeps_deterministic(self, mock_generate, mock_event):
        # 36, 38
        mock_generate.return_value = (None, "unavailable")
        token = self.login("PRES1", "pass")
        res = client.post(f"/api/events/{mock_event}/analyze", headers={"Authorization": f"Bearer {token}"})
        assert res.status_code == 200
        data = res.json()
        assert "structured_result" in data
        assert data["ai_verdict"] is None
        assert data["ai_verdict_status"] == "unavailable"
        
    @patch("app.routers.events.generate_ai_verdict")
    def test_reanalyze_updates_same_row(self, mock_generate, mock_event):
        # 39, 40
        mock_generate.return_value = ("Second text", "generated")
        token = self.login("PRES1", "pass")
        
        # Create initial verdict
        client.post(f"/api/events/{mock_event}/analyze", headers={"Authorization": f"Bearer {token}"})
        
        # Check total verdicts
        db = TestingSessionLocal()
        count_before = db.query(Verdict).filter(Verdict.event_id == mock_event).count()
        db.close()
        
        res = client.post(f"/api/events/{mock_event}/analyze", headers={"Authorization": f"Bearer {token}"})
        assert res.status_code == 200
        data = res.json()
        assert data["ai_verdict"] == "Second text"
        
        db = TestingSessionLocal()
        count_after = db.query(Verdict).filter(Verdict.event_id == mock_event).count()
        db.close()
        
        assert count_before == count_after == 1
        
    def test_council_member_forbidden(self, mock_event):
        # 41
        token = self.login("MEMBER1", "pass")
        res = client.post(f"/api/events/{mock_event}/analyze", headers={"Authorization": f"Bearer {token}"})
        assert res.status_code == 403
        
    @patch("app.routers.events.generate_ai_verdict")
    def test_get_verdict_does_not_call_groq(self, mock_generate, mock_event):
        # 44, 46
        mock_generate.return_value = ("Test Event is Feasible 67.86", "generated")
        token = self.login("PRES1", "pass")
        client.post(f"/api/events/{mock_event}/analyze", headers={"Authorization": f"Bearer {token}"})
        mock_generate.reset_mock()
        
        res = client.get(f"/api/events/{mock_event}/verdict", headers={"Authorization": f"Bearer {token}"})
        assert res.status_code == 200
        mock_generate.assert_not_called()
        
    @patch("app.routers.events.generate_ai_verdict")
    def test_get_ranked_verdicts_does_not_call_groq(self, mock_generate, mock_event):
        # 45, 49, 50
        mock_generate.return_value = ("Test Event is Feasible 67.86", "generated")
        token = self.login("PRES1", "pass")
        # First analyze to generate a verdict
        client.post(f"/api/events/{mock_event}/analyze", headers={"Authorization": f"Bearer {token}"})
        mock_generate.reset_mock()
        
        res = client.get(f"/api/verdicts", headers={"Authorization": f"Bearer {token}"})
        assert res.status_code == 200
        mock_generate.assert_not_called()
        data = res.json()
        assert len(data) > 0
        assert data[0]["ai_verdict"] == "Test Event is Feasible 67.86"
        assert data[0]["ai_verdict_status"] == "generated"

    def test_no_passwords_or_keys_exposed(self, mock_event):
        # 47, 48
        token = self.login("PRES1", "pass")
        res = client.get(f"/api/events/{mock_event}/verdict", headers={"Authorization": f"Bearer {token}"})
        data = res.json()
        text_dump = str(data)
        assert "password" not in text_dump
        assert "api_key" not in text_dump
        assert settings.GROQ_API_KEY not in text_dump if settings.GROQ_API_KEY else True
