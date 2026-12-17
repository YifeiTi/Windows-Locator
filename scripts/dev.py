"""Run the whole app for development: Postgres, the API, and Vite. Ctrl+C stops the last two."""

import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

from ensure_db import REPO_ROOT, ensure_db, get_settings

BACKEND = REPO_ROOT / "backend"
FRONTEND = REPO_ROOT / "frontend"
WINDOWS = os.name == "nt"


def start(command: list[str], cwd: Path) -> subprocess.Popen[bytes]:
    # On Linux and Mac each child leads its own process group, so stop() reaches its children.
    return subprocess.Popen(command, cwd=cwd, start_new_session=not WINDOWS)


def stop(process: subprocess.Popen[bytes]) -> None:
    if process.poll() is None:
        if WINDOWS:
            # /T includes children: uvicorn --reload runs the API in a subprocess.
            subprocess.run(
                ["taskkill", "/T", "/F", "/PID", str(process.pid)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        else:
            os.killpg(process.pid, signal.SIGTERM)
    try:
        process.wait(timeout=10)
    except subprocess.TimeoutExpired:
        process.kill()


def interrupt(*_: object) -> None:
    raise KeyboardInterrupt


def main() -> int:
    settings = get_settings()
    node = shutil.which("node")
    # Running Vite through node, not npm, avoids npm's "Terminate batch job?" prompt on Windows.
    vite = FRONTEND / "node_modules" / "vite" / "bin" / "vite.js"
    if node is None:
        sys.exit("Node.js isn't installed. See README.md.")
    if not vite.exists():
        sys.exit("Frontend packages aren't installed. Run `make setup` first.")

    signal.signal(signal.SIGTERM, interrupt)
    processes: list[subprocess.Popen[bytes]] = []
    try:
        ensure_db(settings)
        subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", "head"], cwd=BACKEND, check=True
        )
        uvicorn = [sys.executable, "-m", "uvicorn", "app.main:app", "--reload"]
        uvicorn += ["--reload-dir", "app", "--host", "127.0.0.1", "--port", str(settings.api_port)]
        processes.append(start(uvicorn, BACKEND))
        processes.append(start([node, str(vite)], FRONTEND))
        print(f"\nWindow Locator: http://localhost:{settings.web_port}  (Ctrl+C to stop)\n")
        while all(process.poll() is None for process in processes):
            time.sleep(0.5)
        print("\nThe API or Vite stopped, so everything is shutting down. See the error above.")
        return 1
    except KeyboardInterrupt:
        print("\nStopping. Postgres keeps running; `make stop` stops it.")
        return 0
    except subprocess.CalledProcessError:
        sys.exit("Database migration failed. See the error above.")
    finally:
        for process in processes:
            stop(process)


if __name__ == "__main__":
    sys.exit(main())
