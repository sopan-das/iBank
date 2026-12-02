from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.constants import STAFF_ROLES, Role
from app.core.dependencies import get_current_user, require_roles
from app.database.session import get_db
from app.models.account import Account
from app.models.user import User
from app.schemas.account import AccountCreate, AccountOut, AccountStatusUpdate, StatementOut
from app.schemas.common import Page
from app.services import account as account_service
from app.services import pdf
from app.services.statement import build_statement

router = APIRouter(prefix="/accounts", tags=["Accounts"])


@router.post("", response_model=AccountOut, status_code=201)
def create_account(data: AccountCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return account_service.create_account(db, user, data.customer_id, data.account_type.value)


@router.get("", response_model=Page[AccountOut])
def list_accounts(customer_id: int | None = None, page: int = Query(1, ge=1),
                  page_size: int = Query(50, ge=1, le=100),
                  user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    stmt = select(Account)
    if user.role == Role.CUSTOMER.value:
        stmt = stmt.where(Account.customer_id == user.customer_id)
    elif customer_id:
        stmt = stmt.where(Account.customer_id == customer_id)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    items = db.scalars(stmt.order_by(Account.id.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    return Page(items=items, total=total, page=page, page_size=page_size)


@router.get("/{account_id}", response_model=AccountOut)
def get_account(account_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return account_service.get_account_for_user(db, account_id, user)


@router.patch("/{account_id}/status", response_model=AccountOut)
def update_status(account_id: int, data: AccountStatusUpdate,
                  staff: User = Depends(require_roles(*STAFF_ROLES)), db: Session = Depends(get_db)):
    account = account_service.get_account_for_user(db, account_id, staff)
    return account_service.change_status(db, account, data.status.value, staff)


@router.get("/{account_id}/statement", response_model=StatementOut)
def statement(account_id: int, date_from: date | None = None, date_to: date | None = None,
              format: Literal["json", "pdf"] = "json",
              user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    account = account_service.get_account_for_user(db, account_id, user)
    result = build_statement(db, account, date_from, date_to)
    if format == "pdf":
        return Response(pdf.statement_pdf(result), media_type="application/pdf",
                        headers={"Content-Disposition": f"attachment; filename=statement-{account.account_number}.pdf"})
    return result
