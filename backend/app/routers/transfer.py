from fastapi import APIRouter, Depends, Header
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.transaction import TransferOut, TransferRequest
from app.services import transfer as transfer_service

router = APIRouter(prefix="/transfers", tags=["Transfers"])


@router.post("", response_model=TransferOut, status_code=201)
def make_transfer(data: TransferRequest, idempotency_key: str | None = Header(default=None),
                  user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return transfer_service.transfer(db, user, data.from_account_number, data.to_account_number,
                                     data.amount, data.description, idempotency_key)
