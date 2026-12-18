"""All configuration comes from the environment or the repo-root .env file."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=REPO_ROOT / ".env", env_ignore_empty=True, extra="ignore"
    )

    db_port: int = 5432
    api_port: int = 8000
    web_port: int = 5173

    database_url: str | None = None
    test_database_url: str | None = None

    @property
    def dev_db_url(self) -> str:
        return self.database_url or self._local_url("window_locator")

    @property
    def test_db_url(self) -> str:
        return self.test_database_url or self._local_url("window_locator_test")

    def _local_url(self, name: str) -> str:
        # Matches the development-only credentials in docker-compose.yml.
        return f"postgresql+psycopg://window_locator:window_locator@127.0.0.1:{self.db_port}/{name}"


@lru_cache
def get_settings() -> Settings:
    return Settings()
