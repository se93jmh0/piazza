import os
from datetime import datetime, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

# Hardcode a secret before we import any of the Pizza codes.
os.environ["JWT_SECRET"] = "0123456789ABCDEF0123456789ABCDEF"

from application import create_app
from database import create_sqlite_engine, get_db
from modules.discussions.topics_registry import TopicsRegistry
from modules.discussions.utils import get_current_time


@pytest.fixture(scope="session")
def override_piazza_db_dir():
    class DbDir:
        def __init__(self):
            self.path = None

    return DbDir()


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

    return FakeTime()


@pytest.fixture
def client(
    tmp_path,
    override_piazza_db_dir,
    session_frobbers,
    fake_time,
):
    """Use this fixture for FastAPI integration tests that use a temporary,
    throwaway, database."""

    foo = override_piazza_db_dir.path
    if foo is None:
        foo = tmp_path

    engine = create_sqlite_engine(foo / "piazza-test.db")
    sessions = sessionmaker(bind=engine)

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
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        engine.dispose()
