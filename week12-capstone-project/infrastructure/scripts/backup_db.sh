#!/usr/bin/env bash
set -euo pipefail

TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="${BACKUP_DIR:-./backups}"
mkdir -p "$BACKUP_DIR"

pg_dump "${DATABASE_URL:-postgresql://taskflow:taskflow_dev_password@localhost:5432/taskflow_db}" \
  --format=custom \
  --file="$BACKUP_DIR/taskflow_${TIMESTAMP}.dump"

echo "Backup written to $BACKUP_DIR/taskflow_${TIMESTAMP}.dump"

