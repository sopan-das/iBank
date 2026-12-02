from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import Money


class InvoiceCreate(BaseModel):
    account_number: str = Field(min_length=5, max_length=20)
    description: str = Field(min_length=3, max_length=200)
    amount: Money


class InvoiceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    invoice_number: str
    account_id: int
    description: str
    amount: Decimal
    status: str
    created_at: datetime
