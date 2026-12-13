import os
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

# Hardcode a secret before we import any of the Pizza codes.
os.environ["JWT_SECRET"] = "0123456789ABCDEF0123456789ABCDEF"

from application import create_app
from database import create_sqlite_engine, get_db
from modules.discussions.topics_registry import TopicsRegistry
from utils import get_current_time


@pytest.fixture
def session_frobbers():
    """Use this fixture to configure the SQLAlchemy Sessions implied by users
    of the client fixture."""

    return []


@pytest.fixture
def fake_time():
    """Use this fixture to set the current time."""

    class FakeTime:
        def __init__(self):
            self.time = datetime.now(timezone.utc)

        def set(self, time: str):
            self.time = datetime.strptime(time, "%Y-%m-%dT%H:%M:%S%z")

        def now(self, add_seconds: int = 0):
            return (self.time + timedelta(seconds=add_seconds)).strftime(
                "%Y-%m-%dT%H:%M:%SZ"
            )

    return FakeTime()


@pytest.fixture
def app_factory(tmp_path, session_frobbers, fake_time):
    """Use this fixture directly for the ability to create multiple
    applications during the lifetime of a single test."""

    engine = create_sqlite_engine(tmp_path / "piazza-test.db")
    sessions = sessionmaker(bind=engine)
    apps = []

    def make_app():
        TopicsRegistry._reset()
        app = create_app(engine)

        def override_db():
            with sessions() as session:
                for frob in session_frobbers:
                    frob(session)
                yield session

        def override_current_time():
            return fake_time.time

        app.dependency_overrides[get_db] = override_db
        app.dependency_overrides[get_current_time] = override_current_time

        apps.append(app)

        return app

    yield make_app

    for app in apps:
        app.dependency_overrides.clear()

    engine.dispose()


@pytest.fixture
def client(app_factory):
    """Use this fixture for FastAPI integration tests that use a temporary,
    throwaway, database."""

    with TestClient(app_factory()) as test_client:
        yield test_client
