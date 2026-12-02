from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.constants import STAFF_ROLES, Role
from app.core.dependencies import get_current_user, require_roles
from app.core.exceptions import AppError
from app.database.session import get_db
from app.models.user import User
from app.schemas.common import Page
from app.schemas.customer import CustomerCreate, CustomerOut, CustomerUpdate
from app.services import customer as customer_service

router = APIRouter(prefix="/customers", tags=["Customers"])
staff_only = require_roles(*STAFF_ROLES)


@router.post("", response_model=CustomerOut, status_code=201)
def create_customer(data: CustomerCreate, staff: User = Depends(staff_only), db: Session = Depends(get_db)):
    return customer_service.create_customer(db, data, staff)


@router.get("", response_model=Page[CustomerOut])
def list_customers(search: str | None = None, status: str | None = None,
                   page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
                   staff: User = Depends(staff_only), db: Session = Depends(get_db)):
    items, total = customer_service.list_customers(db, search, status, page, page_size)
    return Page(items=items, total=total, page=page, page_size=page_size)


@router.get("/me", response_model=CustomerOut)
def my_profile(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if user.customer_id is None:
        raise AppError("This user has no customer profile", 404)
    return customer_service.get_customer_or_404(db, user.customer_id)


def _check_allowed(user: User, customer_id: int) -> None:
    if user.role == Role.CUSTOMER.value and user.customer_id != customer_id:
        raise AppError("Customer not found", 404)


@router.get("/{customer_id}", response_model=CustomerOut)
def get_customer(customer_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _check_allowed(user, customer_id)
    return customer_service.get_customer_or_404(db, customer_id)


@router.patch("/{customer_id}", response_model=CustomerOut)
def update_customer(customer_id: int, data: CustomerUpdate, user: User = Depends(get_current_user),
                    db: Session = Depends(get_db)):
    _check_allowed(user, customer_id)
    if user.role == Role.CUSTOMER.value and data.status is not None:
        raise AppError("Customers cannot change their own status", 403)
    customer = customer_service.get_customer_or_404(db, customer_id)
    return customer_service.update_customer(db, customer, data, user)
