"""The double-entry ledger. EVERY money movement in iBank goes through post_journal_entry().

Rule: total debits == total credits.
For a customer account (a liability for the bank): credit = balance goes UP, debit = goes DOWN.
  Deposit    : debit BANK_CASH,            credit customer account
  Withdrawal : debit customer account,     credit BANK_CASH
  Transfer   : debit sender account,       credit receiver account
  Fee        : debit customer account,     credit FEE_INCOME
"""
import secrets
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.models.account import Account
from app.models.transaction import JournalEntry, LedgerEntry, Transaction

ZERO = Decimal("0.00")


@dataclass
class Line:
    """One debit-or-credit line of a journal entry."""
    debit: Decimal = ZERO
    credit: Decimal = ZERO
    account: Account | None = None      # a customer account ...
    bank_ledger: str | None = None      # ... or a bank book such as BANK_CASH
    tx_type: str = ""
    related_account_number: str | None = None


def new_reference() -> str:
    return f"TXN-{datetime.now(timezone.utc):%Y%m%d}-{secrets.token_hex(4).upper()}"


def idempotency_value(user_id: int, key: str | None) -> str | None:
    return f"{user_id}:{key}" if key else None


def find_by_idempotency_key(db: Session, user_id: int, key: str | None) -> JournalEntry | None:
    """If this request was already processed, return the old result instead of paying twice."""
    value = idempotency_value(user_id, key)
    if value is None:
        return None
    return db.scalar(select(JournalEntry).where(JournalEntry.idempotency_key == value))


def transactions_of(db: Session, entry: JournalEntry) -> list[Transaction]:
    return list(db.scalars(select(Transaction).where(Transaction.journal_entry_id == entry.id)
                           .order_by(Transaction.id)))


def post_journal_entry(db: Session, entry_type: str, description: str | None, lines: list[Line],
                       user_id: int, idempotency_key: str | None = None,
                       reversal_of_id: int | None = None) -> tuple[JournalEntry, list[Transaction]]:
    """Writes the journal entry, ledger lines, new balances and customer transactions.
    The caller must already hold locks on the accounts, and must commit afterwards."""
    total_debit = sum((l.debit for l in lines), ZERO)
    total_credit = sum((l.credit for l in lines), ZERO)
    if total_debit != total_credit or total_debit <= 0:
        raise AppError("Journal entry is not balanced", 500)

    try:
        entry = JournalEntry(reference=new_reference(), entry_type=entry_type, description=description,
                             idempotency_key=idempotency_value(user_id, idempotency_key),
                             created_by_user_id=user_id, reversal_of_id=reversal_of_id)
        db.add(entry)
        db.flush()  # gives entry an id
        transactions = []
        for number, line in enumerate(lines, start=1):
            db.add(LedgerEntry(journal_entry_id=entry.id,
                               account_id=line.account.id if line.account else None,
                               bank_ledger=line.bank_ledger, debit=line.debit, credit=line.credit))
            if line.account is None:
                continue
            new_balance = line.account.balance + line.credit - line.debit
            if new_balance < 0:
                raise AppError("Insufficient balance", 400)
            line.account.balance = new_balance
            tx = Transaction(reference=f"{entry.reference}-{number}", journal_entry_id=entry.id,
                             account_id=line.account.id, transaction_type=line.tx_type,
                             direction="credit" if line.credit > 0 else "debit",
                             amount=line.credit + line.debit, balance_after=new_balance,
                             description=description, related_account_number=line.related_account_number)
            db.add(tx)
            transactions.append(tx)
        db.flush()
        return entry, transactions
    except AppError:
        db.rollback()  # undo everything: no half-finished money movement
        raise


def save(db: Session) -> None:
    """Commit. If a unique rule is broken (duplicate request at the same moment) -> 409."""
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise AppError("Duplicate or conflicting request. Please check your transaction history.", 409)
