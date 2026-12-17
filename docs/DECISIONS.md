# Decisions log

Decisions D1–D11 are in `docs/PLAN.md` §2. Record new decisions here under the heading of the
milestone you're working on, never at the end of the file, so parallel branches don't
conflict. Number new decisions `M<N>-<k>` (for example `M3-2`) so two lanes can't pick the
same number.

Format: **M3-2 (claude). Short title.** What was decided, why, and what it affects.

If a decision contradicts PLAN.md, don't record it here. Stop and ask the human.

## M0
**M0-1 (claude). uv manages Python and backend packages.** PLAN.md asks for a Python lock file but
names no tool. uv gives us `backend/uv.lock`, the virtual environment, and the Python download in
one tool that works the same on Windows, CI, and cloud agents. After changing dependencies in
`pyproject.toml`, run `uv lock --project backend` and commit the lock file. The Makefile uses
`--locked`, so a stale lock file fails instead of changing silently.

**M0-2 (claude). Never use conda's Python.** The owner's PowerShell starts in conda's `(base)`, and
uv would otherwise build the environment from conda's Python. `python-preference = "only-managed"`
in `backend/pyproject.toml` makes uv use only its own Python 3.12. Packages go only in
`backend/.venv`. Never run `pip install` or `conda install` for this project.

**M0-3 (claude). Makefile recipes are single plain commands.** On Windows, make runs them with
cmd.exe, and `bash` from PowerShell opens WSL. So recipes use no shell syntax, and anything longer
is a Python script in `scripts/`. `agent_setup.sh` is the only bash script and is Linux-only.

**M0-4 (claude). `scripts/ensure_db.py` creates the databases and `pg_trgm`.** Docker, CI, and cloud
agents all go through it (`make db`, also run by `make dev`, `make test`, and `make migrate`)
instead of each having its own init script. M1's first migration should still run
`CREATE EXTENSION IF NOT EXISTS pg_trgm` (and `citext`) so production gets them.

**M0-5 (claude). Version limits.** SQLAlchemy stays on 2.0.x as AGENTS.md says, though 2.1 is out.
TypeScript stays on 6.0 because typescript-eslint doesn't support 7 yet. Node 24 is the version
used by CI and cloud agents (`.node-version`).

**M0-6 (claude). Health always returns 200 while the API runs.** It is a liveness check, so a
database problem shows up as `"database": "unavailable"` in the body, not as an error status.

**M0-7 (claude). CI also runs `agent_setup.sh`** in a plain `ubuntu:24.04` container, because cloud
agents depend on it and nobody would otherwise notice it breaking.

## M1
_none yet_

## M2
_none yet_

## M3
_none yet_

## M4
_none yet_

## M5
_none yet_

## M6
_none yet_

## M7
_none yet_

## M8
_none yet_

## M9
_none yet_
