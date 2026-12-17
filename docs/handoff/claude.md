# Claude handoff

Only Claude edits this file. Update it at the end of every session, finished or not.
Write it for a fresh session that has no chat history.

## Current
- Milestone: M0 Scaffold (plan approved by the human on 2026-12-17)
- Role: builder (see docs/ASSIGNMENTS.md)
- Branch: `claude/m0-scaffold`
- PR: none yet
- State: code written; local checks that need Postgres are not done

## Done this session
- Deleted the stray top-level `ASSIGNMENTS.md` in its own commit (the human asked for this).
- Backend, frontend, Makefile, scripts, compose file, CI, README. Decisions M0-1 to M0-7.

## Next step
- On the human's Windows PC, with conda `(base)` active: `make setup`, `make lint`, `make test`,
  `make dev` (check the page at 390px and 1280px, and that Ctrl+C leaves nothing running).
- Run two clones at once with different `.env` ports.
- Confirm CI is green, then open the PR from the template and list the deleted file in it.

## Blocked on / questions for the human
- Docker Desktop crashes on start on this PC: it can't delete a leftover socket,
  `%LOCALAPPDATA%\Docker\run\dockerInference`. The human needs to clear it.
- `make` and `gh` are not installed yet.

## Things the other agent should know
- Run `make setup` after pulling. Every `make` command works from PowerShell.
- Your clone needs its own `.env`; README "Two copies at once" has example ports.
- Codex cloud: the setup script is `bash scripts/agent_setup.sh`. Rerun it if the container
  restarts, because Postgres won't be running.
- M0 has no migrations. `test_database.py` upgrades and downgrades the test database, so it
  covers new migrations automatically.
