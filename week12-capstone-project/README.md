# TaskFlow Pro — Full-Stack Python Capstone Project

TaskFlow Pro is a production-ready full-stack project management and real-time team collaboration platform built with **FastAPI**, **SQLAlchemy 2.0**, **React 18**, **TypeScript**, **Redux Toolkit**, **Tailwind CSS**, **Recharts**, **Docker**, **Kubernetes**, **Terraform**, and **GitHub Actions CI/CD**.

---

## Core Features

- **Authentication & Security**: JWT access/refresh tokens, OAuth2 provider login (GitHub/Google), role-based access control, OWASP security headers, and sliding-window rate limiting.
- **Kanban & Gantt Planning**: Drag-and-drop Kanban board across 5 workflow columns plus a proportional Gantt timeline view.
- **Real-Time Collaboration**: WebSocket channels for live board synchronization, collaborative project notes, `@mention` alerts, and instant notifications.
- **Custom Workflow Automation**: Automated rules triggered on status transitions (e.g., auto-tag `#shipped` when moving to `done`).
- **Team Analytics & Exports**: Cached Sprint Burndown, Team Velocity, predictive delivery forecasting, plus UTF-8 **CSV** and **PDF** report exports.
- **Ecosystem Integrations & PWA**: GitHub, GitLab, Slack, Teams webhook connectors, iCal (`.ics`) calendar sync, dark/light theme, `i18n` (`EN` / `ES` / `FR`), and PWA offline manifest + service worker.

## Technology Stack

- **Backend**: Python 3.11+, FastAPI, SQLAlchemy 2.0, Alembic, Pydantic v2, PyJWT, Celery, Redis, Pytest
- **Frontend**: React 18, TypeScript, Vite, Redux Toolkit, React Router, Tailwind CSS, Recharts, Lucide React, Vitest
- **Infrastructure**: Docker (multi-stage builds), Docker Compose, Nginx, PostgreSQL 16, Redis 7, Prometheus, Grafana, Kubernetes (HPA + Ingress), Terraform (AWS), GitHub Actions

## Quick Start

### 1. Local Backend

```bash
cd backend
python -m venv .venv
pip install -r requirements.txt
uvicorn main:app --app-dir src --reload --port 8000
```

- OpenAPI / Swagger UI: `http://127.0.0.1:8000/docs`
- Demo credentials (seeded automatically): `demo` / `DemoPass123!`

### 2. Local Frontend

```bash
cd frontend
npm install
npm run dev
```

- Web App: `http://127.0.0.1:5173`

### 3. Full-Stack Docker Compose

```bash
docker compose up --build -d
```

## Documentation

- [Architecture Overview](docs/architecture.md)
- [API Reference](docs/api.md)
- [Development Guide](docs/development.md)
- [Deployment & DevOps](docs/deployment.md)
- [User Guide](docs/user-guide.md)
- [Portfolio & Career Preparation](docs/portfolio-and-career.md)

## License

Licensed under the [MIT License](LICENSE).

