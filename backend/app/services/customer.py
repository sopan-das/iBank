"""Customer business logic."""
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.models.customer import Customer
from app.models.user import User
from app.schemas.customer import CustomerCreate, CustomerUpdate
from app.services.audit import log_action


def get_customer_or_404(db: Session, customer_id: int) -> Customer:
    customer = db.get(Customer, customer_id)
    if customer is None:
        raise AppError("Customer not found", 404)
    return customer


def create_customer(db: Session, data: CustomerCreate, staff: User) -> Customer:
    email = data.email.lower()
    if db.scalar(select(Customer.id).where(Customer.email == email)):
        raise AppError("A customer with this email already exists", 409)
    customer = Customer(full_name=data.full_name, email=email, phone=data.phone,
                        date_of_birth=data.date_of_birth)
    db.add(customer)
    try:
        db.flush()
    except IntegrityError:  # two requests with the same email at the same time
        db.rollback()
        raise AppError("A customer with this email already exists", 409)
    log_action(db, staff.id, "customer_created", f"customer_id={customer.id}")
    db.commit()
    return customer


def list_customers(db: Session, search: str | None, status: str | None, page: int, page_size: int):
    stmt = select(Customer)
    if search:
        like = f"%{search}%"
        stmt = stmt.where(or_(Customer.full_name.ilike(like), Customer.email.ilike(like),
                              Customer.phone.ilike(like)))
    if status:
        stmt = stmt.where(Customer.status == status)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    items = db.scalars(stmt.order_by(Customer.id.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    return items, total


def update_customer(db: Session, customer: Customer, data: CustomerUpdate, user: User) -> Customer:
    changes = data.model_dump(exclude_unset=True)  # only the fields the client sent
    for field, value in changes.items():
        setattr(customer, field, value.value if hasattr(value, "value") else value)
    log_action(db, user.id, "customer_updated", f"customer_id={customer.id} fields={list(changes)}")
    db.commit()
    return customer
