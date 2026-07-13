from pydantic import BaseModel
from datetime import datetime
from app.models.user import UserRole

class UserBase(BaseModel):
    member_id: str
    full_name: str
    role: UserRole
    is_active: bool = True

class UserCreate(UserBase):
    password: str

class UserResponse(UserBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True
