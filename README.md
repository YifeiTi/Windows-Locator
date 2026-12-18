# Window Locator

A phone-friendly map of the store that shows where every window is. What it does and why is in
[docs/PLAN.md](docs/PLAN.md). How the two coding agents work on it is in
[AGENTS.md](AGENTS.md) and [docs/COLLABORATION.md](docs/COLLABORATION.md).

## Install (Windows, PowerShell)

You need Git, [Docker Desktop](https://www.docker.com/products/docker-desktop/), and:

```powershell
winget install --id astral-sh.uv -e
winget install --id ezwinports.make -e
winget install --id OpenJS.NodeJS.24 -e
winget install --id GitHub.cli -e
```

Open a new PowerShell window afterwards so it finds them, then run `gh auth login` once.

You don't need to install Python. `uv` downloads Python 3.12 for this project and keeps all
packages in `backend/.venv`. If your prompt shows `(base)`, that's fine: conda's Python is never
used or changed.

## Set up

```powershell
Copy-Item .env.example .env
make setup
```

Run `make setup` again whenever `uv.lock` or `package-lock.json` changes.

If a Postgres is already installed on this computer, it probably uses port 5432, and the app
reports "password authentication failed". Set `DB_PORT=5433` in `.env` to use another port.

## Run

Start Docker Desktop, then:

```powershell
make dev
```

Open http://localhost:5173. The API's own docs are at http://localhost:8000/docs. Ctrl+C stops
the app. Postgres keeps running in Docker until `make stop`.

| Command | What it does |
|---|---|
| `make dev` | Starts Postgres, applies migrations, and runs the API and the web page |
| `make test` | Backend tests, frontend type check, and frontend tests |
| `make lint` | Style checks for the backend, scripts, and frontend |
| `make migrate` | Applies database migrations |
| `make stop` | Stops Postgres. Data is kept |

## Two copies at once

Give the second clone its own `.env` with different values for all four settings, for example:

```
COMPOSE_PROJECT_NAME=window-locator-codex
DB_PORT=5433
API_PORT=8001
WEB_PORT=5174
```

## Without Docker (cloud agents)

On a fresh Ubuntu 24.04 container, `bash scripts/agent_setup.sh` installs everything and starts
a local Postgres. Run it again if the container restarts. To use any other Postgres, set
`DATABASE_URL` and `TEST_DATABASE_URL`.
