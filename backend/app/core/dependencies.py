"""Reusable checks for API endpoints: who is logged in, and what are they allowed to do."""
from datetime import datetime, timezone

from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.security import decode_token
from app.database.session import get_db
from app.models.audit import RevokedToken
from app.models.user import User

# This tells Swagger where the login endpoint is (the "Authorize" button)
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


def get_token_data(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> dict:
    data = decode_token(token)
    if data is None or db.get(RevokedToken, data["jti"]) is not None:
        raise HTTPException(status_code=401, detail="Invalid or expired token",
                            headers={"WWW-Authenticate": "Bearer"})
    return data


def get_current_user(data: dict = Depends(get_token_data), db: Session = Depends(get_db)) -> User:
    user = db.get(User, int(data["sub"]))
    if user is None or not user.is_active:
        raise HTTPException(status_code=401, detail="User not found or deactivated")
    return user


def require_roles(*allowed_roles: str):
    """Usage: Depends(require_roles("admin", "employee"))"""

    def checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in allowed_roles:
            raise HTTPException(status_code=403, detail="You do not have permission for this action")
        return user

    return checker


def now_utc() -> datetime:
    return datetime.now(timezone.utc)
