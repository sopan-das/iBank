from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from app.core.constants import AccountStatus, AccountType


class AccountCreate(BaseModel):
    customer_id: int | None = None  # customers leave this empty (their own id is used)
    account_type: AccountType


class AccountStatusUpdate(BaseModel):
    status: AccountStatus


class AccountOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    account_number: str
    customer_id: int
    account_type: str
    status: str
    balance: Decimal
    opened_at: datetime


class StatementOut(BaseModel):
    account_number: str
    customer_name: str
    date_from: date | None
    date_to: date | None
    opening_balance: Decimal
    total_credits: Decimal
    total_debits: Decimal
    closing_balance: Decimal
    items: list["TransactionOut"]


from app.schemas.transaction import TransactionOut  # noqa: E402

StatementOut.model_rebuild()
