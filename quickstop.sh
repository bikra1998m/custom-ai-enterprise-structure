#!/usr/bin/env bash
set -euo pipefail

if docker compose version >/dev/null 2>&1; then
  COMPOSE=(docker compose)
elif command -v docker-compose >/dev/null 2>&1; then
  COMPOSE=(docker-compose)
else
  echo "Docker Compose command not found"
  exit 1
fi

echo "Stopping Custom AI services..."
"${COMPOSE[@]}" down
echo "Services stopped."

