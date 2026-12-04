#!/usr/bin/env bash
set -euo pipefail

echo "Building and deploying TaskFlow Pro stack with zero-downtime recreate..."
docker compose build
docker compose up -d --remove-orphans
docker compose ps

