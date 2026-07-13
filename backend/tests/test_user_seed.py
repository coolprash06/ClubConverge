import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.database import Base
from app.models.user import User, UserRole
from app.seed.users import seed_users, PREDEFINED_USERS
from app.services.password_service import verify_password

@pytest.fixture
def db_session():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()

def test_seed_users(db_session):
    # Run seed initially
    seed_users(db_session)
    
    users = db_session.query(User).all()
    assert len(users) == 11
    
    # 10 members, 1 president
    members = [u for u in users if u.role == UserRole.council_member]
    presidents = [u for u in users if u.role == UserRole.president]
    
    assert len(members) == 10
    assert len(presidents) == 1
    
    # Check that every member_id is unique
    member_ids = [u.member_id for u in users]
    assert len(member_ids) == len(set(member_ids))
    
    # Check that passwords are hashed
    demo_user = db_session.query(User).filter(User.member_id == "MTC001").first()
    assert demo_user.password_hash != "demo_password_member"
    assert verify_password("demo_password_member", demo_user.password_hash) is True
    
    # Run seed again to check idempotency
    seed_users(db_session)
    users_after_second_seed = db_session.query(User).all()
    assert len(users_after_second_seed) == 11
