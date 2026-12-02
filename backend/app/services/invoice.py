"""Service-charge invoices. A fee is a real money movement: debit customer, credit FEE_INCOME."""
import secrets
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.constants import FEE_INCOME, Role, TxType
from app.core.exceptions import AppError
from app.models.account import Account
from app.models.invoice import Invoice
from app.models.user import User
from app.services.account import ensure_usable, lock_account_by_number
from app.services.audit import log_action
from app.services.ledger import Line, post_journal_entry, save


def charge_fee(db: Session, staff: User, account_number: str, description: str, amount: Decimal) -> Invoice:
    account = lock_account_by_number(db, account_number)
    ensure_usable(account)
    entry, _ = post_journal_entry(
        db, TxType.FEE.value, description,
        [Line(debit=amount, account=account, tx_type=TxType.FEE.value),
         Line(credit=amount, bank_ledger=FEE_INCOME)], staff.id)
    invoice = Invoice(invoice_number=f"INV-{datetime.now(timezone.utc):%Y%m%d}-{secrets.token_hex(3).upper()}",
                      account_id=account.id, journal_entry_id=entry.id, description=description,
                      amount=amount, issued_by_user_id=staff.id)
    db.add(invoice)
    log_action(db, staff.id, "fee_charged", f"{account_number} amount={amount}")
    save(db)
    return invoice


def list_invoices(db: Session, user: User, page: int, page_size: int):
    stmt = select(Invoice)
    if user.role == Role.CUSTOMER.value:
        stmt = stmt.join(Account, Account.id == Invoice.account_id).where(Account.customer_id == user.customer_id)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    items = db.scalars(stmt.order_by(Invoice.id.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    return items, total


def get_invoice(db: Session, user: User, invoice_id: int) -> Invoice:
    invoice = db.get(Invoice, invoice_id)
    if invoice is None:
        raise AppError("Invoice not found", 404)
    account = db.get(Account, invoice.account_id)
    if user.role == Role.CUSTOMER.value and account.customer_id != user.customer_id:
        raise AppError("Invoice not found", 404)
    return invoice
