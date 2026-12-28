# Shepherd API

FastAPI backend for CloudSwift Shepherd (Python 3.12, `uv`, PostgreSQL + Alembic).

## One-command local database + API setup

From the repo root:

```powershell
docker compose up --build
```

This starts PostgreSQL, runs `alembic upgrade head`, and starts the API at `http://localhost:8000/healthz`.

## Local API development (without containerizing the API)

```powershell
docker compose up -d postgres
cd api
copy .env.example .env
uv sync
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
```

## Checks

```powershell
cd api
uv run ruff check .
uv run ruff format --check .
uv run pytest
```
