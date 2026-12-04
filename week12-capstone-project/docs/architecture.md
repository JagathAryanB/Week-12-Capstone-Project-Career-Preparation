# TaskFlow Pro — System Architecture

## 1. High-Level Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                       CloudFront CDN                        │
├─────────────────────────────────────────────────────────────┤
│  Load Balancer → Auto-scaling Group (3-10 instances, HPA)   │
├─────────────────────────────────────────────────────────────┤
│  FastAPI (Backend) | React 18 (Frontend) | Nginx (Proxy)    │
├─────────────────────────────────────────────────────────────┤
│  PostgreSQL (Primary + Replica) | Redis Cluster | S3/Local  │
└─────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────────┐
│  Monitoring Stack: Prometheus + Grafana + AlertManager      │
└─────────────────────────────────────────────────────────────┘
```

## 2. Database Entity Relationship Model

- **User** (`users`): `id`, `email`, `username`, `full_name`, `hashed_password`, `role`, `oauth_provider`
- **Project** (`projects`): `id`, `name`, `key`, `description`, `status`, `owner_id`, `start_date`, `target_date`
- **ProjectMember** (`project_members`): many-to-many user/project role mapping
- **Task** (`tasks`): `id`, `project_id`, `title`, `status`, `priority`, `position`, `story_points`, `start_date`, `due_date`, `tags`, `assignee_id`, `reporter_id`
- **TaskComment** (`task_comments`): task discussions with `@username` mention extraction
- **TaskAttachment** (`task_attachments`): validated file uploads linked to tasks
- **WorkflowRule** (`workflow_rules`): automated status-change rules (`add_tag`, `set_priority`, `notify_owner`)
- **DocumentPage** (`document_pages`): collaborative Markdown notes synced over WebSockets
- **Notification** (`notifications`): real-time inbox notifications
- **ActivityLog** (`activity_logs`): audit log feeding team analytics
- **WebhookIntegration** (`webhook_integrations`): GitHub, GitLab, Slack, Teams, and Calendar connectors

## 3. Caching, Rate Limiting & Real-Time Flow

1. **Caching (`utils/cache.py`)**: Analytics computations are cached in Redis (with thread-safe TTL in-memory fallback in local dev) and invalidated immediately on task mutations.
2. **Rate Limiting & Security Headers (`utils/rate_limiter.py`)**: Sliding-window per-IP rate limiting + OWASP headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`).
3. **WebSockets (`services/websocket_manager.py`)**: Project rooms broadcast Kanban drags, task creations, comments, and collaborative doc edits in real time; user channels deliver `@mention` notifications.
4. **Background Tasks (`services/tasks_worker.py`)**: Celery dispatches outgoing webhook pings and weekly digests asynchronously (with eager execution fallback when no Redis broker is configured).

