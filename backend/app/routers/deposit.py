from fastapi import APIRouter, Depends, Header
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.transaction import MoneyRequest, TransactionOut
from app.services import transaction as tx_service

router = APIRouter(prefix="/deposits", tags=["Deposits"])


@router.post("", response_model=TransactionOut, status_code=201)
def make_deposit(data: MoneyRequest, idempotency_key: str | None = Header(default=None),
                 user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Send an 'Idempotency-Key' header so a retry never deposits twice."""
    return tx_service.deposit(db, user, data.account_number, data.amount, data.description, idempotency_key)
