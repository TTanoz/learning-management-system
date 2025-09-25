from pydantic import BaseModel, EmailStr, ConfigDict
from app.models.user import Roles
from datetime import date, datetime


class UserBase(BaseModel):
    email: EmailStr
    full_name: str
    role: Roles

class UserCreate(UserBase):
    password: str

class UserRead(UserBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(
        from_attributes=True
    )