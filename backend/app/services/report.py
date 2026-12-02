"""Reports for staff: summaries, CSV export and ledger reconciliation."""
import csv
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from io import StringIO

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.account import Account
from app.models.customer import Customer
from app.models.transaction import JournalEntry, LedgerEntry, Transaction
from app.services.transaction import day_end, day_start

PERIOD_DAYS = {"daily": 1, "weekly": 7, "monthly": 30}


def summary(db: Session, period: str) -> dict:
    now = datetime.now(timezone.utc)
    start = day_start(now.date()) - timedelta(days=PERIOD_DAYS[period] - 1)
    rows = db.execute(select(Transaction.transaction_type, func.count(), func.coalesce(func.sum(Transaction.amount), 0))
                      .where(Transaction.created_at >= start).group_by(Transaction.transaction_type)).all()
    return {"period": period, "from": start.date(), "to": now.date(),
            "rows": [{"type": t, "count": c, "total": Decimal(str(total))} for t, c, total in rows]}


def transactions_csv(db: Session, date_from: date | None, date_to: date | None) -> str:
    stmt = select(Transaction).order_by(Transaction.id)
    if date_from:
        stmt = stmt.where(Transaction.created_at >= day_start(date_from))
    if date_to:
        stmt = stmt.where(Transaction.created_at < day_end(date_to))
    out = StringIO()
    writer = csv.writer(out)
    writer.writerow(["reference", "created_at", "account_id", "type", "direction", "amount", "balance_after", "description"])
    for t in db.scalars(stmt):
        writer.writerow([t.reference, t.created_at.isoformat(), t.account_id, t.transaction_type,
                         t.direction, t.amount, t.balance_after, t.description or ""])
    return out.getvalue()


def reconcile(db: Session) -> dict:
    """Checks the books: (1) every journal entry balances, (2) every balance matches its ledger."""
    unbalanced = db.execute(
        select(LedgerEntry.journal_entry_id, func.sum(LedgerEntry.debit), func.sum(LedgerEntry.credit))
        .group_by(LedgerEntry.journal_entry_id)
        .having(func.sum(LedgerEntry.debit) != func.sum(LedgerEntry.credit))).all()
    mismatches = []
    ledger_sums = {a_id: (d, c) for a_id, d, c in db.execute(
        select(LedgerEntry.account_id, func.sum(LedgerEntry.debit), func.sum(LedgerEntry.credit))
        .where(LedgerEntry.account_id.is_not(None)).group_by(LedgerEntry.account_id))}
    for account in db.scalars(select(Account)):
        debit, credit = ledger_sums.get(account.id, (0, 0))
        expected = Decimal(str(credit)) - Decimal(str(debit))
        if expected != account.balance:
            mismatches.append({"account_number": account.account_number, "balance": account.balance,
                               "ledger_balance": expected})
    return {"ok": not unbalanced and not mismatches,
            "unbalanced_journal_entries": [row[0] for row in unbalanced], "balance_mismatches": mismatches}


def dashboard_stats(db: Session) -> dict:
    return {"customers": db.scalar(select(func.count(Customer.id))),
            "accounts": db.scalar(select(func.count(Account.id))),
            "total_deposits_held": Decimal(str(db.scalar(select(func.coalesce(func.sum(Account.balance), 0))))),
            "journal_entries": db.scalar(select(func.count(JournalEntry.id)))}
