# TaskFlow Pro — Local Development Guide

## Prerequisites

- Python 3.11+
- Node.js 20+ and npm 10+

## Backend Setup & Run

```bash
cd week12-capstone-project/backend
python -m venv .venv
# Activate venv or set PYTHONPATH=.venv/Lib/site-packages;src
pip install -r requirements.txt
uvicorn main:app --app-dir src --reload --port 8000
```

By default, the backend uses a local SQLite database (`taskflow.db`) and an in-memory cache/eager Celery fallback so no external database or Redis daemon is required for local development. On first startup, demo user (`demo` / `DemoPass123!`) and sample project data are seeded automatically.

### Running Backend Tests

```bash
cd week12-capstone-project/backend
pytest tests --cov=src --cov-report=term-missing
```

### Database Migrations (Alembic)

```bash
cd week12-capstone-project/backend
alembic upgrade head
```

## Frontend Setup & Run

```bash
cd week12-capstone-project/frontend
npm install
npm run dev
```

Vite proxies `/api/*` and `/ws/*` to `http://127.0.0.1:8000`.

### Frontend Checks

```bash
npm run lint
npm test
npm run build
```

