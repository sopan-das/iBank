"""Fund transfer between two accounts. Atomic: both balances change, or neither."""
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.constants import TxType
from app.core.exceptions import AppError
from app.models.transaction import JournalEntry
from app.models.user import User
from app.schemas.transaction import TransferOut
from app.services.account import ensure_usable, lock_accounts_by_numbers
from app.services.ledger import (Line, find_by_idempotency_key, post_journal_entry, save,
                                 transactions_of)
from app.models.transaction import Transaction


def _build_response(entry: JournalEntry, txs: list[Transaction], from_no: str, to_no: str) -> TransferOut:
    sender_tx = txs[0]
    return TransferOut(reference=entry.reference, from_account_number=from_no, to_account_number=to_no,
                       amount=sender_tx.amount, sender_balance_after=sender_tx.balance_after,
                       created_at=entry.created_at)


def transfer(db: Session, user: User, from_no: str, to_no: str, amount: Decimal,
             description: str | None, idempotency_key: str | None) -> TransferOut:
    old = find_by_idempotency_key(db, user.id, idempotency_key)
    if old:
        return _build_response(old, transactions_of(db, old), from_no, to_no)

    if from_no == to_no:
        raise AppError("Sender and receiver must be different accounts", 400)

    # Lock BOTH accounts (always in the same order) so nobody can change them mid-transfer
    accounts = lock_accounts_by_numbers(db, [from_no, to_no])
    sender, receiver = accounts[from_no], accounts[to_no]

    if user.role == "customer" and sender.customer_id != user.customer_id:
        raise AppError("You can only transfer from your own account", 403)
    ensure_usable(sender)
    ensure_usable(receiver)

    entry, txs = post_journal_entry(
        db, TxType.TRANSFER_OUT.value, description or f"Transfer to {to_no}",
        [Line(debit=amount, account=sender, tx_type=TxType.TRANSFER_OUT.value,
              related_account_number=to_no),
         Line(credit=amount, account=receiver, tx_type=TxType.TRANSFER_IN.value,
              related_account_number=from_no)],
        user.id, idempotency_key)
    save(db)
    return _build_response(entry, txs, from_no, to_no)
