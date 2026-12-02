from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.core.constants import Role


class EmployeeCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    position: str = Field(min_length=2, max_length=100)


class EmployeeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int
    full_name: str
    position: str
    created_at: datetime


class UserCreate(BaseModel):
    """Admin creates a login for an existing customer (or another staff user)."""
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    role: Role
    customer_id: int | None = None


class UserActiveUpdate(BaseModel):
    is_active: bool


class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int | None
    action: str
    details: str | None
    created_at: datetime
