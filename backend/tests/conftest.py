"""Test setup. Uses an isolated database: in-memory SQLite by default.
For real PostgreSQL tests set TEST_DATABASE_URL (use a SEPARATE test database!)."""
import os
import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401  (registers all tables)
from app.core.security import hash_password
from app.database.base import Base
from app.database.session import get_db
from app.main import app
from app.models.user import User

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")
IS_POSTGRES = bool(TEST_DATABASE_URL and TEST_DATABASE_URL.startswith("postgresql"))


@pytest.fixture
def session_factory():
    if TEST_DATABASE_URL:
        engine = create_engine(TEST_DATABASE_URL)
    else:
        engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield sessionmaker(bind=engine, autoflush=False)
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def client(session_factory):
    def override_get_db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


def login(client, email, password="Password123"):
    r = client.post("/api/v1/auth/login", data={"username": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture
def admin_headers(client, session_factory):
    with session_factory() as db:
        db.add(User(email="admin@ibank.com", hashed_password=hash_password("Password123"), role="admin"))
        db.commit()
    return login(client, "admin@ibank.com")


@pytest.fixture
def make_customer(client):
    """Registers a customer user. Returns (headers, customer_id)."""
    def _make(name="Test User"):
        email = f"{uuid.uuid4().hex[:8]}@example.com"
        r = client.post("/api/v1/auth/register",
                        json={"full_name": name, "email": email, "password": "Password123"})
        assert r.status_code == 201, r.text
        return login(client, email), r.json()["customer_id"]
    return _make


@pytest.fixture
def make_account(client, admin_headers):
    """Opens an account for a customer id, optionally funded. Returns the account JSON."""
    def _make(customer_id, funds=None, account_type="savings"):
        r = client.post("/api/v1/accounts", json={"customer_id": customer_id, "account_type": account_type},
                        headers=admin_headers)
        assert r.status_code == 201, r.text
        account = r.json()
        if funds:
            d = client.post("/api/v1/deposits", json={"account_number": account["account_number"], "amount": funds},
                            headers=admin_headers)
            assert d.status_code == 201, d.text
        return account
    return _make
