"""Database connection. One session = one conversation with the database."""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings

if settings.database_url.startswith("sqlite"):
    engine = create_engine(settings.database_url)
else:
    # pool_pre_ping checks a connection is alive before using it
    engine = create_engine(settings.database_url, pool_pre_ping=True, pool_size=10, max_overflow=20)

SessionLocal = sessionmaker(bind=engine, autoflush=False)


def get_db():
    """FastAPI dependency: each request gets its own session and it is always closed."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
