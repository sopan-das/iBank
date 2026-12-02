"""Account business logic + helpers used by money operations."""
import secrets

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.constants import STAFF_ROLES, Role
from app.core.exceptions import AppError
from app.models.account import Account
from app.models.customer import Customer
from app.models.user import User
from app.services.audit import log_action


def generate_account_number(db: Session) -> str:
    """12 digits, starts with 10. Retries until it is unique."""
    while True:
        number = "10" + "".join(str(secrets.randbelow(10)) for _ in range(10))
        if not db.scalar(select(Account.id).where(Account.account_number == number)):
            return number


def can_access(user: User, account: Account) -> bool:
    """Staff can see every account. A customer can see only their own."""
    return user.role in STAFF_ROLES or account.customer_id == user.customer_id


def get_account_for_user(db: Session, account_id: int, user: User) -> Account:
    account = db.get(Account, account_id)
    # Same 404 for "missing" and "not yours" so nobody can probe other accounts
    if account is None or not can_access(user, account):
        raise AppError("Account not found", 404)
    return account


def create_account(db: Session, user: User, customer_id: int | None, account_type: str) -> Account:
    if user.role == Role.CUSTOMER.value:
        customer_id = user.customer_id  # customers can only open accounts for themselves
    if customer_id is None:
        raise AppError("customer_id is required", 422)
    customer = db.get(Customer, customer_id)
    if customer is None:
        raise AppError("Customer not found", 404)
    if customer.status != "active":
        raise AppError("Customer is not active", 400)
    account = Account(account_number=generate_account_number(db), customer_id=customer_id,
                      account_type=account_type)
    db.add(account)
    db.flush()
    log_action(db, user.id, "account_opened", f"account={account.account_number}")
    db.commit()
    return account


def change_status(db: Session, account: Account, new_status: str, user: User) -> Account:
    old = account.status
    account.status = new_status
    log_action(db, user.id, "account_status_changed", f"{account.account_number}: {old} -> {new_status}")
    db.commit()
    return account


def lock_account_by_number(db: Session, number: str) -> Account:
    """Loads an account and LOCKS its row (SELECT ... FOR UPDATE).
    Other requests wanting the same account must wait until we commit.
    populate_existing makes sure we read the newest balance, not an old cached copy."""
    account = db.scalar(select(Account).where(Account.account_number == number)
                        .with_for_update().execution_options(populate_existing=True))
    if account is None:
        raise AppError(f"Account {number} not found", 404)
    return account


def lock_accounts_by_numbers(db: Session, numbers: list[str]) -> dict[str, Account]:
    """Locks several accounts in ID order. Same order for everyone = no deadlocks."""
    rows = db.scalars(select(Account).where(Account.account_number.in_(numbers))
                      .order_by(Account.id).with_for_update()
                      .execution_options(populate_existing=True)).all()
    found = {a.account_number: a for a in rows}
    for number in numbers:
        if number not in found:
            raise AppError(f"Account {number} not found", 404)
    return found


def lock_accounts_by_ids(db: Session, ids: list[int]) -> dict[int, Account]:
    rows = db.scalars(select(Account).where(Account.id.in_(ids)).order_by(Account.id)
                      .with_for_update().execution_options(populate_existing=True)).all()
    return {a.id: a for a in rows}


def ensure_usable(account: Account) -> None:
    """Money can only move on active accounts of active customers."""
    if account.status != "active":
        raise AppError(f"Account {account.account_number} is {account.status}", 400)
    if account.customer.status != "active":
        raise AppError(f"Customer of account {account.account_number} is {account.customer.status}", 400)
