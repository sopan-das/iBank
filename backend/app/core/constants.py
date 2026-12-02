"""Fixed values used everywhere. Keeping them here avoids typing mistakes."""
from enum import Enum


class Role(str, Enum):
    CUSTOMER = "customer"
    ADMIN = "admin"
    EMPLOYEE = "employee"


class CustomerStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    BLOCKED = "blocked"


class AccountType(str, Enum):
    SAVINGS = "savings"
    CURRENT = "current"


class AccountStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    FROZEN = "frozen"
    BLOCKED = "blocked"


class TxType(str, Enum):
    DEPOSIT = "deposit"
    WITHDRAWAL = "withdrawal"
    TRANSFER_IN = "transfer_in"
    TRANSFER_OUT = "transfer_out"
    FEE = "fee"
    REVERSAL = "reversal"


STAFF_ROLES = (Role.ADMIN.value, Role.EMPLOYEE.value)

# Names of the bank's own ledger books (these are not customer accounts)
BANK_CASH = "BANK_CASH"
FEE_INCOME = "FEE_INCOME"
