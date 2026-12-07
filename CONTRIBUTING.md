# Rnold Contributing Guide

Below you will find instructions for developing Rnold.

## Local Development

### Prerequisites

- **Python 3.13+:** https://www.python.org/ (or let `uv` install it)
- **uv:** https://docs.astral.sh/uv/
- **PostgreSQL:** https://www.postgresql.org/
- **Node.js 24:** https://nodejs.org/en
- **Docker** (optional, for the containerized backend): https://www.docker.com/

### Setup

Each command block below starts from the repo root.

1. Install backend dependencies and create your `.env`:
```bash
cd backend
uv sync
cp .env.example .env
```
2. Fill in `backend/.env`. For local development over HTTP, set `HTTPS_ONLY=False`.
3. Create the database and apply migrations:
```bash
createdb rnold
cd backend
uv run alembic upgrade head
```
4. (Optional) Load sample data:
```bash
psql -v ON_ERROR_STOP=1 -d rnold -f scripts/seed_rnold.sql
```
5. Install frontend dependencies:
```bash
cd frontend
npm install
```
6. Install the pre-commit hooks (ruff, mypy):
```bash
uv run --project backend pre-commit install
```

### Running

- Backend (http://localhost:8000):
```bash
cd backend
uv run fastapi dev
```
  - API docs: Swagger UI at `/docs`, ReDoc at `/redoc`
- Frontend (http://localhost:5173, proxies `/api` to the backend):
```bash
cd frontend
npm run dev
```

### Docker

The compose file runs the backend only, applies migrations on startup, and connects to PostgreSQL on your host. It reads `backend/.env` and needs `PG_PASSWORD` set in a `.env` at the repo root.
```bash
docker compose up --build
```

### Migrations

- Autogenerate a migration after changing models (review the generated script before committing):
```bash
cd backend
uv run alembic revision --autogenerate -m "describe the change"
```
- Apply migrations:
```bash
cd backend
uv run alembic upgrade head
```

### Checks

These match CI; run them before opening a PR.
```bash
cd backend
uv run ruff format --check . && uv run ruff check . && uv run mypy . && uv run pytest
```
```bash
cd frontend
npm run lint && npm run build
```
