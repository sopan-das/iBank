"""Admin-only pages: employees, users, audit logs, dashboard numbers, ledger check."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.dependencies import require_roles
from app.core.exceptions import AppError
from app.core.security import hash_password
from app.database.session import get_db
from app.models.audit import AuditLog
from app.models.customer import Customer
from app.models.employee import Employee
from app.models.user import User
from app.schemas.admin import (AuditLogOut, EmployeeCreate, EmployeeOut, UserActiveUpdate, UserCreate)
from app.schemas.auth import UserOut
from app.schemas.common import Page
from app.services import report as report_service
from app.services.audit import log_action

router = APIRouter(prefix="/admin", tags=["Admin"])
admin_only = require_roles("admin")


def _email_free(db: Session, email: str) -> None:
    if db.scalar(select(User.id).where(User.email == email)):
        raise AppError("This email is already used by a user", 409)


@router.get("/stats")
def stats(admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    return report_service.dashboard_stats(db)


@router.get("/reconcile")
def reconcile(admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    """Checks that all balances match the ledger and all entries are balanced."""
    return report_service.reconcile(db)


@router.post("/employees", response_model=EmployeeOut, status_code=201)
def create_employee(data: EmployeeCreate, admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    email = data.email.lower()
    _email_free(db, email)
    user = User(email=email, hashed_password=hash_password(data.password), role="employee")
    db.add(user)
    db.flush()
    employee = Employee(user_id=user.id, full_name=data.full_name, position=data.position)
    db.add(employee)
    log_action(db, admin.id, "employee_created", email)
    db.commit()
    return employee


@router.get("/employees", response_model=list[EmployeeOut])
def list_employees(admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    return db.scalars(select(Employee).order_by(Employee.id)).all()


@router.post("/users", response_model=UserOut, status_code=201)
def create_user(data: UserCreate, admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    email = data.email.lower()
    _email_free(db, email)
    if data.role.value == "customer":
        if data.customer_id is None or db.get(Customer, data.customer_id) is None:
            raise AppError("A valid customer_id is required for customer users", 422)
    user = User(email=email, hashed_password=hash_password(data.password), role=data.role.value,
                customer_id=data.customer_id if data.role.value == "customer" else None)
    db.add(user)
    log_action(db, admin.id, "user_created", f"{email} role={data.role.value}")
    db.commit()
    return user


@router.patch("/users/{user_id}/active", response_model=UserOut)
def set_user_active(user_id: int, data: UserActiveUpdate, admin: User = Depends(admin_only),
                    db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if user is None:
        raise AppError("User not found", 404)
    if user.id == admin.id:
        raise AppError("You cannot deactivate yourself", 400)
    user.is_active = data.is_active
    log_action(db, admin.id, "user_blocked" if not data.is_active else "user_unblocked", f"user_id={user_id}")
    db.commit()
    return user


@router.get("/audit-logs", response_model=Page[AuditLogOut])
def audit_logs(action: str | None = None, page: int = Query(1, ge=1), page_size: int = Query(50, ge=1, le=200),
               admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    stmt = select(AuditLog)
    if action:
        stmt = stmt.where(AuditLog.action == action)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    items = db.scalars(stmt.order_by(AuditLog.id.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    return Page(items=items, total=total, page=page, page_size=page_size)
