from sqlalchemy.orm import Session
from app.models.user import User, UserRole
from app.services.password_service import get_password_hash

# Predefined accounts
PREDEFINED_USERS = [
    {"member_id": f"MTC{i:03}", "full_name": f"Council Member {i}", "role": UserRole.council_member, "password": "demo_password_member"}
    for i in range(1, 11)
] + [
    {"member_id": "PRESIDENT001", "full_name": "Club President", "role": UserRole.president, "password": "demo_password_president"}
]

def seed_users(db: Session):
    for user_data in PREDEFINED_USERS:
        existing_user = db.query(User).filter(User.member_id == user_data["member_id"]).first()
        if not existing_user:
            hashed_pw = get_password_hash(user_data["password"])
            db_user = User(
                member_id=user_data["member_id"],
                full_name=user_data["full_name"],
                role=user_data["role"],
                password_hash=hashed_pw
            )
            db.add(db_user)
    db.commit()
