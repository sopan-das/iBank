"""Creates the first admin user.   Usage:  python -m app.create_admin admin@ibank.com MyPassword123"""
import sys

from sqlalchemy import select

import app.models  # noqa: F401
from app.core.security import hash_password
from app.database.session import SessionLocal
from app.models.user import User


def main() -> None:
    if len(sys.argv) != 3:
        print("Usage: python -m app.create_admin <email> <password>")
        sys.exit(1)
    email, password = sys.argv[1].lower(), sys.argv[2]
    with SessionLocal() as db:
        if db.scalar(select(User.id).where(User.email == email)):
            print("User already exists")
            return
        db.add(User(email=email, hashed_password=hash_password(password), role="admin"))
        db.commit()
        print(f"Admin created: {email}")


if __name__ == "__main__":
    main()
