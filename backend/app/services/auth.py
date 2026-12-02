"""Registration, login and logout logic."""
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.core.security import create_access_token, hash_password, verify_password
from app.models.audit import RevokedToken
from app.models.customer import Customer
from app.models.user import User
from app.schemas.auth import RegisterRequest
from app.services.audit import log_action


def register_customer(db: Session, data: RegisterRequest) -> User:
    email = data.email.lower()
    if db.scalar(select(User.id).where(User.email == email)) or \
            db.scalar(select(Customer.id).where(Customer.email == email)):
        raise AppError("This email is already registered", 409)
    customer = Customer(full_name=data.full_name, email=email, phone=data.phone)
    db.add(customer)
    db.flush()  # flush gives the customer an id without finishing the transaction
    user = User(email=email, hashed_password=hash_password(data.password),
                role="customer", customer_id=customer.id)
    db.add(user)
    log_action(db, None, "register", f"New customer {email}")
    db.commit()
    return user


def login(db: Session, email: str, password: str) -> str:
    user = db.scalar(select(User).where(User.email == email.lower()))
    # Same message for "no such user" and "wrong password" (do not help attackers)
    if user is None or not verify_password(password, user.hashed_password):
        log_action(db, user.id if user else None, "login_failed", email)
        db.commit()
        raise AppError("Incorrect email or password", 401)
    if not user.is_active:
        log_action(db, user.id, "login_blocked", "Deactivated user tried to log in")
        db.commit()
        raise AppError("This user is deactivated", 403)
    log_action(db, user.id, "login_success", email)
    db.commit()
    return create_access_token(user.id, user.role)


def logout(db: Session, token_data: dict, user_id: int) -> None:
    """Stores the token id so the token cannot be used again."""
    expires = datetime.fromtimestamp(token_data["exp"], tz=timezone.utc)
    db.add(RevokedToken(jti=token_data["jti"], expires_at=expires))
    log_action(db, user_id, "logout")
    db.commit()
