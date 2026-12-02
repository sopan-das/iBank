from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.core.constants import CustomerStatus


class CustomerCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    phone: str | None = Field(default=None, max_length=30)
    date_of_birth: date | None = None


class CustomerUpdate(BaseModel):
    """All fields optional: PATCH changes only what is sent."""
    full_name: str | None = Field(default=None, min_length=2, max_length=100)
    phone: str | None = Field(default=None, max_length=30)
    date_of_birth: date | None = None
    status: CustomerStatus | None = None


class CustomerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    full_name: str
    email: str
    phone: str | None
    date_of_birth: date | None
    status: str
    created_at: datetime
