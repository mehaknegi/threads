import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import database
from app.database import Base, get_db
from app.main import app
from app.services import ai_check, moderation
from app.services.rate_limit import comment_limiter

engine = create_engine("sqlite://", connect_args={"check_same_thread": False},
                       poolclass=StaticPool)
TestSession = sessionmaker(bind=engine, autoflush=False)


class FakeChecker:
    """Behaves like the real checker but is fully controllable in tests."""
    def __init__(self):
        self.mode = "clean"   # clean | flag | error

    def check(self, text, timeout):
        if self.mode == "error":
            raise ai_check.CheckError("down")
        if self.mode == "flag":
            return ai_check.CheckResult(True, "test flag")
        return ai_check.CheckResult(False, "")


@pytest.fixture(autouse=True)
def env(monkeypatch):
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)

    def override():
        db = TestSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override
    monkeypatch.setattr(database, "SessionLocal", TestSession)  # background jobs
    monkeypatch.setattr(moderation, "RETRY_DELAYS", (0, 0, 0))  # no waiting in tests
    comment_limiter.reset()
    comment_limiter.limit = 1000                                # rate tests lower it
    yield
    comment_limiter.limit = 5
    app.dependency_overrides.clear()


@pytest.fixture
def checker(monkeypatch):
    fake = FakeChecker()
    monkeypatch.setattr(ai_check, "checker", fake)
    return fake


@pytest.fixture
def client():
    return TestClient(app)


ALICE = {"X-User-Id": "alice-1234"}
BOB = {"X-User-Id": "bob-12345"}
MOD = {"X-User-Id": "mod-12345", "X-Role": "moderator"}


def post(client, text, parent_id=None, headers=ALICE):
    return client.post("/api/comments", json={"text": text, "parent_id": parent_id},
                       headers=headers)


def listing(client, headers=ALICE, **params):
    return client.get("/api/comments", params=params, headers=headers).json()
