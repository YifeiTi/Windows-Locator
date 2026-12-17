from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_session
from app.main import create_app


@pytest.fixture(scope="session")
def test_db_url() -> str:
    settings = get_settings()
    test, dev = make_url(settings.test_db_url), make_url(settings.dev_db_url)
    if (test.host, test.port, test.database) == (dev.host, dev.port, dev.database):
        pytest.exit("TEST_DATABASE_URL points at the development database.", returncode=1)
    return settings.test_db_url


@pytest.fixture(scope="session")
def engine(test_db_url: str) -> Iterator[Engine]:
    engine = create_engine(test_db_url, connect_args={"connect_timeout": 3})
    yield engine
    engine.dispose()


@pytest.fixture
def session(engine: Engine) -> Iterator[Session]:
    with Session(engine) as session:
        yield session


@pytest.fixture
def client(session: Session) -> Iterator[TestClient]:
    app = create_app()
    app.dependency_overrides[get_session] = lambda: session
    with TestClient(app) as client:
        yield client
