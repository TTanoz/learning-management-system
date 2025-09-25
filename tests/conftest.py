import os, sys
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.db.base import Base
from app.db.session import get_db
from app.core.security import hash_pw
from app.models.user import User, Roles

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
TEST_DB_URL = "sqlite:///./test_lms.db"

engine = create_engine(
    TEST_DB_URL,
    connect_args={"check_same_thread": False},
    pool_pre_ping=True,
)
TestingSessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False, expire_on_commit=False)

def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield

@pytest.fixture
def client():
    return TestClient(app)

@pytest.fixture
def make_user():
    def _make_user(email="user@example.com", password="secret", role=Roles.student):
        db = TestingSessionLocal()
        try:
            u = User(
                email=email.lower().strip(),
                full_name="Test User",
                role=role,
                password_hash=hash_pw(password),
            )
            db.add(u); db.commit(); db.refresh(u)
            return u
        finally:
            db.close()
    return _make_user

@pytest.fixture
def auth_token(client, make_user):
    def _get(role=Roles.student, email="user@example.com", password="secret"):
        make_user(email=email, password=password, role=role)
        res = client.post("/auth/login", json={"email": email, "password": password})
        assert res.status_code == 200, res.text
        return res.json()["access_token"]
    return _get

@pytest.fixture
def auth_headers(auth_token):
    def _h(role=Roles.student, email="user@example.com", password="secret"):
        token = auth_token(role=role, email=email, password=password)
        return {"Authorization": f"Bearer {token}"}
    return _h