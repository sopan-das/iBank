from fastapi import APIRouter, Depends, Request
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, get_token_data
from app.database.session import get_db
from app.models.user import User
from app.schemas.auth import RegisterRequest, TokenOut, UserOut
from app.services import auth as auth_service

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=UserOut, status_code=201)
def register(data: RegisterRequest, db: Session = Depends(get_db)):
    """Self-registration. Creates a customer profile and a customer login."""
    return auth_service.register_customer(db, data)


@router.post("/login", response_model=TokenOut)
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """Swagger sends the email in the 'username' field (OAuth2 standard)."""
    return TokenOut(access_token=auth_service.login(db, form.username, form.password))


@router.post("/logout", status_code=204)
def logout(token_data: dict = Depends(get_token_data), user: User = Depends(get_current_user),
           db: Session = Depends(get_db)):
    auth_service.logout(db, token_data, user.id)


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user
