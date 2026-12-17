"""Make sure the dev and test databases exist and have pg_trgm.

Uses whatever Postgres is already reachable; otherwise starts the Docker one. Safe to rerun.
"""

import shutil
import socket
import subprocess
import sys
from pathlib import Path

import psycopg
from psycopg import sql
from sqlalchemy.engine import URL, make_url

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "backend"))

from app.config import Settings, get_settings  # noqa: E402


def reachable(url: URL) -> bool:
    try:
        with socket.create_connection((url.host or "127.0.0.1", url.port or 5432), timeout=2):
            return True
    except OSError:
        return False


def start_docker_db() -> None:
    if shutil.which("docker") is None:
        sys.exit(
            "No Postgres is reachable and Docker isn't installed.\n"
            "On Windows or Mac: install and start Docker Desktop, then try again.\n"
            "On a Linux agent container: run `bash scripts/agent_setup.sh`."
        )
    print("Starting Postgres in Docker...", flush=True)
    result = subprocess.run(["docker", "compose", "up", "-d", "--wait", "db"], cwd=REPO_ROOT)
    if result.returncode != 0:
        sys.exit(
            "\nCouldn't start Postgres. Is Docker Desktop running? If the message above says the\n"
            "port is already in use, set a different DB_PORT in .env."
        )


def connect(url: URL, database: str) -> psycopg.Connection:
    return psycopg.connect(
        host=url.host,
        port=url.port,
        user=url.username,
        password=url.password,
        dbname=database,
        connect_timeout=5,
        autocommit=True,
    )


def prepare(url: URL) -> None:
    name = url.database or ""
    try:
        conn = connect(url, name)
    except psycopg.OperationalError:
        # Probably missing. If the cause is something else, this reports it.
        with connect(url, "postgres") as admin:
            exists = admin.execute("SELECT 1 FROM pg_database WHERE datname = %s", (name,))
            if exists.fetchone() is None:
                admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
                print(f"Created database {name}.", flush=True)
        conn = connect(url, name)
    with conn:
        if conn.execute("SELECT 1 FROM pg_extension WHERE extname = 'pg_trgm'").fetchone() is None:
            conn.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")


def ensure_db(settings: Settings) -> None:
    urls = [make_url(settings.dev_db_url), make_url(settings.test_db_url)]
    if not all(reachable(url) for url in urls):
        if settings.database_url or settings.test_database_url:
            sys.exit("Can't reach the Postgres in DATABASE_URL / TEST_DATABASE_URL.")
        start_docker_db()
    for url in urls:
        try:
            prepare(url)
        except psycopg.Error as error:
            sys.exit(
                f"Postgres at {url.host}:{url.port} answered, but database {url.database} "
                f"isn't usable:\n{error}\n"
                "If another Postgres is using that port, set a different DB_PORT in .env."
            )


if __name__ == "__main__":
    ensure_db(get_settings())
    print("Database ready.")
