# AGENTS.md — Window Locator

Both coding agents on this project follow this file: Codex reads it directly, and Claude Code
reads it through the one-line import in `CLAUDE.md`.
Read `docs/PLAN.md` before doing anything. PLAN.md is the source of truth for scope,
architecture, and decisions. If a prompt conflicts with PLAN.md, stop and ask.

## Two agents, one repo

Two agents build this project: **Claude Code** ("Claude" below and in branch names) and **Codex**. You cannot see each other's chats.
The git repo is the only shared memory, so anything the other agent needs to know must be
written down in it. Full protocol: `docs/COLLABORATION.md`.

At the start of every session:
1. `git fetch origin` and check `git status`. Don't start on a dirty tree you don't understand.
2. Read `docs/ASSIGNMENTS.md` (who builds and reviews each milestone), your own handoff file
   `docs/handoff/<claude|codex>.md`, the other agent's handoff file, and `docs/DECISIONS.md`.
3. Skim `git log --oneline -20 origin/main` for what merged since your last session.

While working:
- Only commit to branches named for you: `claude/m<N>-<slug>` or `codex/m<N>-<slug>`.
  Never commit to the other agent's branch. Never push to `main`; the human merges PRs.
- Add the trailer `Agent: claude` or `Agent: codex` to every commit message.
- Only edit your own handoff file. Never edit `docs/ASSIGNMENTS.md` (the human owns it).
- Record decisions under your milestone's heading in `docs/DECISIONS.md`, never at the end of
  the file, so parallel branches don't conflict.

At the end of every session, even an unfinished one: commit and push your branch (a `wip:`
commit is fine), update your handoff file so a fresh session with no chat history can
continue, and record any decisions. A review session has no branch of its own: its PR comment
is the record, and you update your handoff file the next time you're on one of your branches.

### Direct consults (same computer only)

The builder may ask the other agent a question directly by running the other's command-line
tool, as described in `docs/COLLABORATION.md`: Claude runs `codex exec`, and Codex runs
`claude -p --permission-mode plan`. Rules:
- Write each round's question to `.consult/<topic>/q<n>.md` (gitignored) and save the reply as
  `a<n>.md` next to it. At most 3 rounds per topic. If you still disagree after that, bring
  both views to the human.
- If you are the agent being consulted: you are read-only. Skip the start- and end-of-session
  steps, don't fetch, don't commit, and don't edit any file. Answer the latest question, citing
  `docs/PLAN.md` sections or file:line for every claim.
- A consult's chat is not shared memory. Summarize the outcome where the human and future
  sessions will see it: in the plan you send the human, the PR description, or `docs/DECISIONS.md`.
- A consult never replaces the PR review, and agreeing in a consult is not "approved".

## How we work

- Work on exactly one milestone at a time: the one named in the prompt and assigned to you in
  `docs/ASSIGNMENTS.md`. Never start the next one.
- Before writing code, reply with a short plan: files you will create or change, migrations,
  new dependencies, and open questions. Wait for "approved".
- Before opening or updating a PR, rebase on `origin/main` and resolve the conflict hot spots
  listed in `docs/COLLABORATION.md` the way it describes.
- Finish every milestone by opening a PR that fills in `.github/pull_request_template.md`:
  what changed, how to verify it, the actual test results, known gaps, and decisions made.
- If PLAN.md doesn't cover something, choose the simplest option that keeps later milestones
  possible, and record it in `docs/DECISIONS.md`.
- Small, focused commits with conventional messages (`feat:`, `fix:`, `test:`, `chore:`, `docs:`).
- When reviewing the other agent's PR, follow the reviewer prompt in `docs/COLLABORATION.md`:
  comment, don't push commits to their branch.

## Hard rules (do not break these)

1. Sizes are integers in sixteenths of an inch, everywhere in the DB and backend logic. No
   floats for sizes. All parsing and formatting lives in `backend/app/services/dimensions.py`.
   The API returns `*_display` strings; the frontend never does fraction math.
2. Width × height order, always.
3. Every inventory change goes through `backend/app/services/inventory.py` and writes an
   `inventory_events` row in the same transaction. Routers never modify item rows directly.
4. AI output never writes to inventory. Only `POST /api/scans/{id}/commit`, using detections a
   person reviewed, changes inventory.
5. Only detections with final `readability = "clear"` get prefilled size fields. Uncertain,
   unreadable, and no-label detections, and any `visual_estimate`, start with empty size fields
   and show the reading only as a hint. Server readability rules may downgrade the model's
   rating but never upgrade it. Readability rules are pure functions with unit tests.
6. Every schema change is an Alembic migration (autogenerate, then review by hand). Never edit
   an applied migration. Every migration must downgrade cleanly. Use the naming convention in
   `backend/app/db.py` so constraints get stable names.
7. No dependencies beyond the lists below unless you list them in your plan and get approval.
8. No secrets in code or git. All config comes from env via pydantic-settings; keep
   `.env.example` current.
9. Default test runs use `MockExtractor` and never call a live AI API. Live tests are marked
   `@pytest.mark.live` and skip when no API key is set.
10. Auth uses an httpOnly cookie. Never put tokens in localStorage or sessionStorage.

## Stack

Backend: Python 3.12, FastAPI, SQLAlchemy 2.0 (sync, typed `Mapped[]` models), psycopg 3,
Alembic, Pydantic v2, pydantic-settings, argon2-cffi, PyJWT, Pillow, boto3 (prod storage),
Google Gen AI SDK (vision), pytest, httpx (tests), ruff.

Frontend: React + TypeScript (strict) + Vite, React Router, TanStack Query, Tailwind CSS,
vite-plugin-pwa, `qrcode`, openapi-typescript (dev), Vitest, ESLint.

Infra: Docker, docker compose, PostgreSQL 16 with `pg_trgm`, Caddy (prod HTTPS), GitHub Actions.

## Conventions

- API JSON is snake_case, matching the backend. Don't transform keys in the frontend.
- Frontend API types are generated from FastAPI's OpenAPI schema (`npm run gen:api`). Don't
  hand-write response types.
- Feature folders in `frontend/src/features/*`. Function components and hooks only.
- Register backend routers and frontend routes one per line, in alphabetical order, so
  parallel branches merge cleanly.
- Backend layering: `api/` (routers, thin) → `services/` (logic, transactions) → `models/`.
- Service functions take a `Session` and the acting `user_id`; they commit or raise.
- Errors: raise `HTTPException` only in routers; services raise domain errors that routers map
  (404 not found, 409 conflict, 422 validation).

## Commands

- `make dev` starts Postgres, the API, and Vite (proxies `/api`). Ports default to 5432, 8000,
  and 5173 and come from `.env` (`DB_PORT`, `API_PORT`, `WEB_PORT`), so two clones can run side
  by side with different ports and a different `COMPOSE_PROJECT_NAME`.
- `bash scripts/agent_setup.sh` prepares a fresh container with no Docker (cloud agents): it
  installs dependencies and starts a local Postgres for tests.
- `make test` runs backend pytest and frontend typecheck + Vitest.
- `make lint` runs ruff and ESLint.
- `make migrate` runs `alembic upgrade head`. `make seed` loads the sample layout and windows.

## Definition of done (every milestone)

- `make lint` and `make test` pass. Paste the summary lines in the PR description.
- New service logic has tests. Bug fixes come with a test that fails before the fix.
- UI changes are checked at 390px and 1280px wide.
- README and `.env.example` are updated if setup changed.
- Your handoff file is updated and decisions are recorded.

## UI principles

The users are the store owners, non-technical, mostly on phones standing in the store.

- Tap targets at least 44px. No hover-only actions. Works one-handed on a phone.
- The window size is the most important text on screen: large, bold, shown as
  `35 1/2 × 59 1/2` from the API's display field.
- Phone: map with a bottom sheet. Desktop: map with a right-side panel.
- Plain, consistent action names. The button "Move" produces the toast "Moved". Use: "Add window",
  "Move", "Sold / removed", "Scan windows here", "Save", "Where is it?" (search placeholder).
- Errors say what happened and what to do next. Empty states invite the next action
  ("No windows here yet. Add one or scan this rack.").
- Confirm destructive actions.

Look and feel: the map should read like painted floor markings in a warehouse, not a generic
dashboard. Font: Atkinson Hyperlegible (chosen for legibility for older eyes; use tabular
numerals for sizes). Palette: concrete `#DCDFE2` background, slate ink `#1F2A33` text,
frame white `#FFFFFF` surfaces, glass tint `#7FB1BF` for zone fills, safety yellow `#F2C230`
only for search highlights and the selected zone, signal red `#C8412F` for destructive actions
and "needs attention". Spend boldness on the map; keep everything else quiet. Don't use
identical shadowed cards for everything, gradient washes, or ALL-CAPS eyebrow labels.

## Code Review Rules

Both agents apply these when reviewing a PR, and Codex applies them in GitHub reviews.

- P0: any code path that could put a size into inventory, or prefill a size field, from a
  detection whose final readability is not `clear`. Also P0: anything that lets AI output write
  to `items` outside the scan commit endpoint.
- P1: any violation of a Hard rule above.
- P1: more than one Alembic head after rebasing on `main`, or a migration that doesn't
  downgrade.
- P1: hand-edited generated API types in `frontend/src/api/` instead of regenerated ones.
- P1: an inventory mutation without a matching `inventory_events` row in the same transaction.
- P1: a server readability rule that can upgrade the model's rating, or that lacks a unit test.
- P1: a secret, API key, or real store photo committed to git.
- P1: a PR that changes scope beyond its milestone in `docs/PLAN.md` without saying so.
