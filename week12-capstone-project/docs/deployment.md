# TaskFlow Pro — Deployment & DevOps Guide

## 1. Docker Compose (Full Stack + Monitoring)

From `week12-capstone-project/`:

```bash
docker compose up --build -d
```

Services started:
- **Nginx Reverse Proxy**: `http://localhost:80`
- **Frontend (React + Nginx)**: `http://localhost:3000`
- **Backend (FastAPI)**: `http://localhost:8000` (`/docs` for Swagger UI)
- **PostgreSQL 16** & **Redis 7** & **Celery Worker**
- **Prometheus** (`http://localhost:9090`) & **Grafana** (`http://localhost:3001`)

## 2. Cloud Infrastructure (Terraform + AWS)

Provision VPC, S3 encrypted attachment storage, ECR repositories, Multi-AZ RDS PostgreSQL, and ElastiCache Redis:

```bash
cd infrastructure/terraform
terraform init
terraform plan -var="db_password=REPLACE_WITH_SECURE_PASSWORD"
terraform apply -var="db_password=REPLACE_WITH_SECURE_PASSWORD"
```

## 3. Kubernetes Deployment & Auto-Scaling

Apply Kubernetes manifests in `infrastructure/kubernetes/`:

```bash
kubectl apply -f infrastructure/kubernetes/namespace.yaml
kubectl apply -f infrastructure/kubernetes/postgres-statefulset.yaml
kubectl apply -f infrastructure/kubernetes/redis-deployment.yaml
kubectl apply -f infrastructure/kubernetes/backend-deployment.yaml
kubectl apply -f infrastructure/kubernetes/frontend-deployment.yaml
kubectl apply -f infrastructure/kubernetes/hpa.yaml
kubectl apply -f infrastructure/kubernetes/ingress.yaml
```

- **Zero-downtime deployments**: `maxUnavailable: 0` with `/ready` and `/health` probes.
- **Horizontal scaling**: HPA scales backend pods between 3 and 10 replicas at 70% CPU utilization.
- **TLS / SSL**: Ingress annotated for `cert-manager` (`letsencrypt-prod`).

## 4. Backup & Recovery

- Backup: `bash infrastructure/scripts/backup_db.sh`
- Restore: `bash infrastructure/scripts/restore_db.sh backups/taskflow_YYYYMMDD_HHMMSS.dump`

