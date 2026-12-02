from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import Money


class MoneyRequest(BaseModel):
    """Used for deposits and withdrawals."""
    account_number: str = Field(min_length=5, max_length=20)
    amount: Money
    description: str | None = Field(default=None, max_length=200)


class TransferRequest(BaseModel):
    from_account_number: str = Field(min_length=5, max_length=20)
    to_account_number: str = Field(min_length=5, max_length=20)
    amount: Money
    description: str | None = Field(default=None, max_length=200)


class ReverseRequest(BaseModel):
    reason: str = Field(min_length=3, max_length=200)


class TransactionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    reference: str
    account_id: int
    transaction_type: str
    direction: str
    amount: Decimal
    balance_after: Decimal
    description: str | None
    related_account_number: str | None
    created_at: datetime


class TransferOut(BaseModel):
    reference: str
    from_account_number: str
    to_account_number: str
    amount: Decimal
    sender_balance_after: Decimal
    created_at: datetime
