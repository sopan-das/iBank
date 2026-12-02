"""Account statements."""
from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.account import Account
from app.models.transaction import Transaction
from app.schemas.account import StatementOut
from app.services.transaction import day_end, day_start


def build_statement(db: Session, account: Account, date_from: date | None, date_to: date | None) -> StatementOut:
    stmt = select(Transaction).where(Transaction.account_id == account.id)
    opening = Decimal("0.00")
    if date_from:
        stmt = stmt.where(Transaction.created_at >= day_start(date_from))
        # Opening balance = balance after the last transaction BEFORE the start date
        previous = db.scalar(select(Transaction.balance_after)
                             .where(Transaction.account_id == account.id,
                                    Transaction.created_at < day_start(date_from))
                             .order_by(Transaction.id.desc()).limit(1))
        opening = previous if previous is not None else Decimal("0.00")
    if date_to:
        stmt = stmt.where(Transaction.created_at < day_end(date_to))
    items = list(db.scalars(stmt.order_by(Transaction.id)))
    credits = sum((t.amount for t in items if t.direction == "credit"), Decimal("0.00"))
    debits = sum((t.amount for t in items if t.direction == "debit"), Decimal("0.00"))
    closing = items[-1].balance_after if items else opening
    return StatementOut(account_number=account.account_number, customer_name=account.customer.full_name,
                        date_from=date_from, date_to=date_to, opening_balance=opening,
                        total_credits=credits, total_debits=debits, closing_balance=closing,
                        items=items)
