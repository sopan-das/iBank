"""The financial core: journal entries, ledger entries and customer-visible transactions.

JournalEntry  = one money event (a deposit, a transfer ...)
LedgerEntry   = one debit or credit line inside a journal entry. Debits must equal credits.
Transaction   = the line a customer sees on their statement (one per customer account touched).

These three tables are IMMUTABLE: they can never be updated or deleted.
Mistakes are fixed with a new reversal entry.
"""
from datetime import datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Numeric, String, Text, event
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base
from app.models.customer import utcnow


class JournalEntry(Base):
    __tablename__ = "journal_entries"

    id: Mapped[int] = mapped_column(primary_key=True)
    reference: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    entry_type: Mapped[str] = mapped_column(String(20))
    description: Mapped[str | None] = mapped_column(Text)
    # "userid:key" - stops the same request from being processed twice
    idempotency_key: Mapped[str | None] = mapped_column(String(150), unique=True)
    created_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    # unique: one journal entry can be reversed only once
    reversal_of_id: Mapped[int | None] = mapped_column(ForeignKey("journal_entries.id"), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class LedgerEntry(Base):
    __tablename__ = "ledger_entries"
    __table_args__ = (
        CheckConstraint("debit >= 0 AND credit >= 0", name="ck_ledger_non_negative"),
        CheckConstraint("debit = 0 OR credit = 0", name="ck_ledger_one_side_only"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    journal_entry_id: Mapped[int] = mapped_column(ForeignKey("journal_entries.id"), index=True)
    # Customer account line OR a bank book line (BANK_CASH / FEE_INCOME)
    account_id: Mapped[int | None] = mapped_column(ForeignKey("accounts.id"), index=True)
    bank_ledger: Mapped[str | None] = mapped_column(String(30))
    debit: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0.00"))
    credit: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0.00"))


class Transaction(Base):
    __tablename__ = "transactions"

    id: Mapped[int] = mapped_column(primary_key=True)
    reference: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    journal_entry_id: Mapped[int] = mapped_column(ForeignKey("journal_entries.id"), index=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"), index=True)
    transaction_type: Mapped[str] = mapped_column(String(20), index=True)
    direction: Mapped[str] = mapped_column(String(6))  # "credit" = money in, "debit" = money out
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 2))
    balance_after: Mapped[Decimal] = mapped_column(Numeric(18, 2))
    description: Mapped[str | None] = mapped_column(Text)
    related_account_number: Mapped[str | None] = mapped_column(String(20))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


def _block_changes(mapper, connection, target):
    raise ValueError("Financial records are immutable. Use a reversal entry instead.")


for _model in (JournalEntry, LedgerEntry, Transaction):
    event.listen(_model, "before_update", _block_changes)
    event.listen(_model, "before_delete", _block_changes)
