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

MODEL="${OLLAMA_MODEL:-qwen2.5:3b}"

echo "Starting Custom AI services..."
"${COMPOSE[@]}" up -d --build

echo "Ensuring Ollama model is available: ${MODEL}"
if ! "${COMPOSE[@]}" exec -T ollama ollama pull "${MODEL}"; then
  echo "Warning: failed to pull ${MODEL}. Retry manually:"
  echo "  ${COMPOSE[*]} exec ollama ollama pull ${MODEL}"
fi

echo
echo "Running health checks..."
./health-check.sh || true

echo
echo "Service URLs:"
echo "  UI:         http://localhost"
echo "  API:        http://localhost:8080"
echo "  Swagger UI: http://localhost:8080/swagger-ui/index.html"
echo "  Python AI:  http://localhost:8000/docs"
echo "  Ollama:     http://localhost:11434"

