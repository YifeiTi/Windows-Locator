# Recipes run under cmd.exe on Windows and sh elsewhere, so each line is one plain command:
# no bash syntax, no "cd x && y". Anything more involved goes in scripts/*.py.

.PHONY: setup dev stop db test lint migrate

setup:
	uv sync --project backend --locked
	npm --prefix frontend ci

dev:
	uv run --project backend --locked python scripts/dev.py

stop:
	docker compose stop

db:
	uv run --project backend --locked python scripts/ensure_db.py

test: db
	uv run --directory backend --locked pytest
	npm --prefix frontend run typecheck
	npm --prefix frontend test

lint:
	uv run --directory backend --locked ruff check --config pyproject.toml . ../scripts
	uv run --directory backend --locked ruff format --check --config pyproject.toml . ../scripts
	npm --prefix frontend run lint

migrate: db
	uv run --directory backend --locked alembic upgrade head
