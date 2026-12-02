"""Deposits, withdrawals, reversals and transaction history."""
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.constants import BANK_CASH, Role, TxType
from app.core.exceptions import AppError
from app.models.account import Account
from app.models.invoice import Invoice
from app.models.transaction import JournalEntry, LedgerEntry, Transaction
from app.models.user import User
from app.services.account import (can_access, ensure_usable, lock_account_by_number,
                                  lock_accounts_by_ids)
from app.services.audit import log_action
from app.services.ledger import (Line, find_by_idempotency_key, post_journal_entry, save,
                                 transactions_of)


def day_start(d: date) -> datetime:
    return datetime(d.year, d.month, d.day, tzinfo=timezone.utc)


def day_end(d: date) -> datetime:
    return day_start(d) + timedelta(days=1)


def _check_access(user: User, account: Account) -> None:
    if not can_access(user, account):
        raise AppError("Account not found", 404)


def deposit(db: Session, user: User, account_number: str, amount: Decimal,
            description: str | None, idempotency_key: str | None) -> Transaction:
    old = find_by_idempotency_key(db, user.id, idempotency_key)
    if old:
        return transactions_of(db, old)[0]  # same request again -> same answer

    account = lock_account_by_number(db, account_number)
    _check_access(user, account)
    ensure_usable(account)
    _, txs = post_journal_entry(
        db, TxType.DEPOSIT.value, description or "Deposit",
        [Line(debit=amount, bank_ledger=BANK_CASH),
         Line(credit=amount, account=account, tx_type=TxType.DEPOSIT.value)],
        user.id, idempotency_key)
    save(db)
    return txs[0]


def withdraw(db: Session, user: User, account_number: str, amount: Decimal,
             description: str | None, idempotency_key: str | None) -> Transaction:
    old = find_by_idempotency_key(db, user.id, idempotency_key)
    if old:
        return transactions_of(db, old)[0]

    if amount > settings.max_withdrawal_per_transaction:
        raise AppError(f"Maximum per withdrawal is {settings.max_withdrawal_per_transaction}", 400)

    account = lock_account_by_number(db, account_number)  # lock first, then check limits
    _check_access(user, account)
    ensure_usable(account)

    today = day_start(datetime.now(timezone.utc).date())
    withdrawn_today = db.scalar(
        select(func.coalesce(func.sum(Transaction.amount), 0))
        .where(Transaction.account_id == account.id,
               Transaction.transaction_type == TxType.WITHDRAWAL.value,
               Transaction.created_at >= today)) or Decimal("0")
    if Decimal(withdrawn_today) + amount > settings.daily_withdrawal_limit:
        raise AppError(f"Daily withdrawal limit of {settings.daily_withdrawal_limit} exceeded", 400)

    _, txs = post_journal_entry(
        db, TxType.WITHDRAWAL.value, description or "Withdrawal",
        [Line(debit=amount, account=account, tx_type=TxType.WITHDRAWAL.value),
         Line(credit=amount, bank_ledger=BANK_CASH)],
        user.id, idempotency_key)
    save(db)
    return txs[0]


def get_transaction_for_user(db: Session, user: User, transaction_id: int) -> Transaction:
    tx = db.get(Transaction, transaction_id)
    if tx is None or not can_access(user, db.get(Account, tx.account_id)):
        raise AppError("Transaction not found", 404)
    return tx


def list_transactions(db: Session, user: User, account_id: int | None, tx_type: str | None,
                      date_from: date | None, date_to: date | None, q: str | None,
                      page: int, page_size: int):
    stmt = select(Transaction)
    if user.role == Role.CUSTOMER.value:  # customers see only their own accounts
        stmt = stmt.join(Account, Account.id == Transaction.account_id).where(
            Account.customer_id == user.customer_id)
    if account_id:
        stmt = stmt.where(Transaction.account_id == account_id)
    if tx_type:
        stmt = stmt.where(Transaction.transaction_type == tx_type)
    if date_from:
        stmt = stmt.where(Transaction.created_at >= day_start(date_from))
    if date_to:
        stmt = stmt.where(Transaction.created_at < day_end(date_to))
    if q:
        like = f"%{q}%"
        stmt = stmt.where(or_(Transaction.reference.ilike(like), Transaction.description.ilike(like)))
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    items = db.scalars(stmt.order_by(Transaction.id.desc())
                       .offset((page - 1) * page_size).limit(page_size)).all()
    return items, total


def reverse_transaction(db: Session, user: User, transaction_id: int, reason: str) -> list[Transaction]:
    """Corrects a completed transaction by posting the OPPOSITE journal entry.
    The original record stays untouched (immutable history)."""
    tx = db.get(Transaction, transaction_id)
    if tx is None:
        raise AppError("Transaction not found", 404)
    entry = db.get(JournalEntry, tx.journal_entry_id)
    if entry.entry_type == TxType.REVERSAL.value:
        raise AppError("A reversal cannot be reversed", 400)
    if db.scalar(select(JournalEntry.id).where(JournalEntry.reversal_of_id == entry.id)):
        raise AppError("This transaction was already reversed", 400)

    old_lines = db.scalars(select(LedgerEntry).where(LedgerEntry.journal_entry_id == entry.id)).all()
    accounts = lock_accounts_by_ids(db, sorted({l.account_id for l in old_lines if l.account_id}))
    # Swap debit and credit on every line
    new_lines = [Line(debit=l.credit, credit=l.debit,
                      account=accounts.get(l.account_id) if l.account_id else None,
                      bank_ledger=l.bank_ledger, tx_type=TxType.REVERSAL.value) for l in old_lines]
    _, txs = post_journal_entry(db, TxType.REVERSAL.value, f"Reversal of {entry.reference}: {reason}",
                                new_lines, user.id, reversal_of_id=entry.id)
    invoice = db.scalar(select(Invoice).where(Invoice.journal_entry_id == entry.id))
    if invoice:
        invoice.status = "cancelled"
    log_action(db, user.id, "transaction_reversed", f"{entry.reference}. Reason: {reason}")
    save(db)
    return txs
