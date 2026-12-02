from datetime import date

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, require_roles
from app.database.session import get_db
from app.models.account import Account
from app.models.user import User
from app.schemas.common import Page
from app.schemas.transaction import ReverseRequest, TransactionOut
from app.services import pdf
from app.services import transaction as tx_service

router = APIRouter(prefix="/transactions", tags=["Transactions"])


@router.get("", response_model=Page[TransactionOut])
def list_transactions(account_id: int | None = None, type: str | None = None,
                      date_from: date | None = None, date_to: date | None = None, q: str | None = None,
                      page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
                      user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    items, total = tx_service.list_transactions(db, user, account_id, type, date_from, date_to, q, page, page_size)
    return Page(items=items, total=total, page=page, page_size=page_size)


@router.get("/{transaction_id}", response_model=TransactionOut)
def get_transaction(transaction_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return tx_service.get_transaction_for_user(db, user, transaction_id)


@router.get("/{transaction_id}/receipt")
def receipt(transaction_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    tx = tx_service.get_transaction_for_user(db, user, transaction_id)
    account = db.get(Account, tx.account_id)
    data = pdf.receipt_pdf(tx, account.account_number, account.customer.full_name)
    return Response(data, media_type="application/pdf",
                    headers={"Content-Disposition": f"attachment; filename=receipt-{tx.reference}.pdf"})


@router.post("/{transaction_id}/reverse", response_model=list[TransactionOut], status_code=201)
def reverse(transaction_id: int, data: ReverseRequest, admin: User = Depends(require_roles("admin")),
            db: Session = Depends(get_db)):
    """Admin only. Creates opposite entries; the original stays in history."""
    return tx_service.reverse_transaction(db, admin, transaction_id, data.reason)
