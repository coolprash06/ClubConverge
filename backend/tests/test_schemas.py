from app.schemas.user import UserResponse
from app.models.user import UserRole
from datetime import datetime

def test_safe_user_response_schema_excludes_password():
    user_data = {
        "id": 1,
        "member_id": "MTC001",
        "full_name": "Test User",
        "role": UserRole.council_member,
        "is_active": True,
        "created_at": datetime.now(),
        "password_hash": "secret_hash123",
        "password": "plaintext_password"
    }

    # Validate the data against the UserResponse schema
    user_response = UserResponse(**user_data)
    dumped_data = user_response.model_dump()

    assert "password_hash" not in dumped_data
    assert "password" not in dumped_data
    assert dumped_data["member_id"] == "MTC001"
    assert hasattr(user_response, "password_hash") is False
