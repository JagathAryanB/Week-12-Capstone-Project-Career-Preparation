#!/usr/bin/env bash
set -euo pipefail

if [ $# -lt 1 ]; then
  echo "Usage: $0 <path-to-dump-file>"
  exit 1
fi

pg_restore --clean --if-exists --no-owner \
  --dbname="${DATABASE_URL:-postgresql://taskflow:taskflow_dev_password@localhost:5432/taskflow_db}" \
  "$1"

echo "Database restored from $1"

