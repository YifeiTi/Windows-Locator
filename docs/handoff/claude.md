# Claude handoff

Only Claude edits this file. Update it at the end of every session, finished or not.
Write it for a fresh session that has no chat history.

## Current
- Milestone: M0 Scaffold (plan approved by the human on 2026-12-17)
- Role: builder (see docs/ASSIGNMENTS.md)
- Branch: `claude/m0-scaffold`
- PR: open, waiting for Codex's review
- State: done; every "Done when" item checked (evidence in the PR)

## Done this session
- Deleted the stray top-level `ASSIGNMENTS.md` in its own commit (the human asked for this).
- Backend, frontend, Makefile, scripts, compose file, CI, README. Decisions M0-1 to M0-7.
- Checked on the human's Windows PC with conda `(base)` active: lint, tests, `make dev`, the page
  at 390px and 1280px, Ctrl+C, and two copies at once. CI ran both jobs green.

## Next step
- Address the review on the M0 PR. Don't start M1 until M0 is merged and the human asks.

## Blocked on / questions for the human
- None.

## Notes for the next session
- This PC runs a Windows Postgres 18 service on port 5432, so this clone's `.env` uses
  `DB_PORT=5433`.
- `fastapi.testclient` warns that httpx is deprecated in favor of `httpx2`. AGENTS.md lists httpx,
  so it stays until the human decides otherwise.
- Docker Desktop crashed on start once because of a stale `%LOCALAPPDATA%\Docker\run` socket.
  The human renamed the folder to `run.old`, which fixed it.

## Things the other agent should know
- Run `make setup` after pulling. Every `make` command works from PowerShell.
- Your clone needs its own `.env` with ports different from Claude's clone (5433, 8000, 5173)
  and from the Windows Postgres on 5432, for example 5434, 8001, 5174.
- Codex cloud: the setup script is `bash scripts/agent_setup.sh`. Rerun it if the container
  restarts, because Postgres won't be running.
- M0 has no migrations. `test_database.py` upgrades and downgrades the test database, so it
  covers new migrations automatically.
