import pytest

from app.config import Settings


@pytest.fixture(autouse=True)
def clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("DB_PORT", "DATABASE_URL", "TEST_DATABASE_URL"):
        monkeypatch.delenv(name, raising=False)


def test_database_urls_follow_db_port(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DB_PORT", "5544")
    settings = Settings(_env_file=None)
    assert settings.dev_db_url.endswith("@127.0.0.1:5544/window_locator")
    assert settings.test_db_url.endswith("@127.0.0.1:5544/window_locator_test")


def test_explicit_urls_win(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:p@db/dev")
    monkeypatch.setenv("TEST_DATABASE_URL", "postgresql+psycopg://u:p@db/test")
    settings = Settings(_env_file=None)
    assert settings.dev_db_url == "postgresql+psycopg://u:p@db/dev"
    assert settings.test_db_url == "postgresql+psycopg://u:p@db/test"


def test_blank_urls_fall_back_to_the_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "")
    assert Settings(_env_file=None).dev_db_url.endswith(":5432/window_locator")
