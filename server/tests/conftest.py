import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine
from sqlmodel.pool import StaticPool

from app.auth import get_current_user, get_optional_current_user
from app.db import get_session
from app.main import app

TEST_USER_1 = {"id": "user-test-1", "email": "chef1@pasto.app", "name": "Chef One"}
TEST_USER_2 = {"id": "user-test-2", "email": "chef2@pasto.app", "name": "Chef Two"}


@pytest.fixture(name="session")
def session_fixture():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


@pytest.fixture(name="client")
def client_fixture(session: Session):
    def get_session_override():
        return session

    app.dependency_overrides[get_session] = get_session_override
    app.dependency_overrides[get_current_user] = lambda: TEST_USER_1
    app.dependency_overrides[get_optional_current_user] = lambda: TEST_USER_1

    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


@pytest.fixture(name="set_user")
def set_user_fixture():
    def _set_user(user_dict: dict | None):
        app.dependency_overrides[get_current_user] = lambda: user_dict
        app.dependency_overrides[get_optional_current_user] = lambda: user_dict

    return _set_user
