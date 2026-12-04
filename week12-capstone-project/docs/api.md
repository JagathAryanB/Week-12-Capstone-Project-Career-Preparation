# TaskFlow Pro — API Reference

Interactive OpenAPI/Swagger documentation is available at `/docs` and ReDoc at `/redoc` when running the backend server.

## Authentication (`/api/v1/auth`)

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/v1/auth/register` | Register a new user and return JWT access + refresh tokens |
| `POST` | `/api/v1/auth/login` | Login with username or email and password |
| `POST` | `/api/v1/auth/oauth/{provider}` | Authenticate via `github` or `google` OAuth2 provider |
| `POST` | `/api/v1/auth/refresh` | Exchange refresh token for fresh token pair |
| `GET` | `/api/v1/auth/me` | Return authenticated user profile |
| `GET` | `/api/v1/auth/users` | List active workspace users |

## Projects, Docs, Workflows & Exports (`/api/v1/projects`)

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/v1/projects` | List accessible projects |
| `POST` | `/api/v1/projects` | Create project |
| `GET` | `/api/v1/projects/{project_id}` | Get project details |
| `PATCH` | `/api/v1/projects/{project_id}` | Update project |
| `DELETE` | `/api/v1/projects/{project_id}` | Delete project (owner/admin) |
| `GET/POST` | `/api/v1/projects/{project_id}/members` | List or add project members |
| `GET/POST` | `/api/v1/projects/{project_id}/documents` | List or create collaborative notes |
| `PATCH` | `/api/v1/projects/{project_id}/documents/{doc_id}` | Update note & broadcast over WebSocket |
| `GET/POST` | `/api/v1/projects/{project_id}/workflows` | List or create workflow automation rules |
| `GET` | `/api/v1/projects/{project_id}/export/csv` | Export project tasks as UTF-8 CSV |
| `GET` | `/api/v1/projects/{project_id}/export/pdf` | Export project summary as PDF 1.4 |

## Tasks, Comments & Attachments (`/api/v1/tasks`)

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/v1/tasks?project_id=&status=&priority=&search=&tag=` | Search and filter tasks |
| `POST` | `/api/v1/tasks` | Create task, trigger workflows, broadcast WS |
| `PATCH` | `/api/v1/tasks/{task_id}` | Update task fields |
| `POST` | `/api/v1/tasks/{task_id}/move` | Drag-and-drop Kanban column/position move |
| `DELETE` | `/api/v1/tasks/{task_id}` | Delete task |
| `GET/POST` | `/api/v1/tasks/{task_id}/comments` | List or post comments with `@mention` alerts |
| `GET/POST` | `/api/v1/tasks/{task_id}/attachments` | List or upload task attachments |
| `GET` | `/api/v1/tasks/{task_id}/attachments/{att_id}/download` | Download stored attachment |

## Analytics, Notifications, Integrations & WebSockets

- `GET /api/v1/analytics/overview` — Cross-project KPIs and business impact metrics
- `GET /api/v1/analytics/projects/{project_id}` — Burndown, sprint velocity, and predictive delivery date
- `GET /api/v1/notifications`, `POST /api/v1/notifications/{id}/read`, `POST /api/v1/notifications/read-all`
- `GET/POST /api/v1/integrations`, `POST /api/v1/integrations/{id}/test`, `GET /api/v1/integrations/projects/{id}/calendar.ics`
- `WS /ws/projects/{project_id}?token=...` & `WS /ws/notifications?token=...`
- Operations: `GET /health`, `GET /ready`, `GET /metrics`

