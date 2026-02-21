#!/usr/bin/env bash

set -uo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "${ROOT_DIR}"

if docker compose version >/dev/null 2>&1; then
    COMPOSE=(docker compose)
elif command -v docker-compose >/dev/null 2>&1; then
    COMPOSE=(docker-compose)
else
    echo "[FAIL] Docker Compose command not found"
    exit 1
fi

read_env_value() {
    local key="$1"
    local default_value="$2"
    local value=""

    if [ -f ".env" ]; then
        value="$(grep -E "^${key}=" ".env" | tail -n 1 | cut -d'=' -f2- | tr -d '\r')"
    fi

    if [ -n "${value}" ]; then
        printf "%s" "${value}"
    else
        printf "%s" "${default_value}"
    fi
}

POSTGRES_USER="$(read_env_value "POSTGRES_USER" "customai_user")"
POSTGRES_DB="$(read_env_value "POSTGRES_DB" "customai")"
REDIS_PASSWORD="$(read_env_value "REDIS_PASSWORD" "redis_secure_password")"

FAILED=0

echo "Checking Custom AI services health..."
echo ""

mark_failed() {
    FAILED=$((FAILED + 1))
}

check_service() {
    local name="$1"
    local url="$2"

    if curl -sS --max-time 5 -f "${url}" > /dev/null 2>&1; then
        echo "[OK]   ${name}: UP"
        return 0
    fi

    echo "[FAIL] ${name}: DOWN"
    mark_failed
    return 1
}

check_chroma() {
    if curl -sS --max-time 5 -f "http://localhost:8001/api/v1/heartbeat" >/dev/null 2>&1 || \
       curl -sS --max-time 5 -f "http://localhost:8001/api/v2/heartbeat" >/dev/null 2>&1; then
        echo "[OK]   ChromaDB: UP"
        return 0
    fi

    echo "[FAIL] ChromaDB: DOWN"
    mark_failed
    return 1
}

check_ollama() {
    if curl -sS --max-time 5 -f "http://localhost:11434/api/tags" >/dev/null 2>&1; then
        echo "[OK]   Ollama: UP"
        return 0
    fi

    echo "[FAIL] Ollama: DOWN"
    mark_failed
    return 1
}

check_postgres() {
    if "${COMPOSE[@]}" exec -T postgres pg_isready -U "${POSTGRES_USER}" -d "${POSTGRES_DB}" >/dev/null 2>&1; then
        echo "[OK]   PostgreSQL: UP"
        return 0
    fi

    echo "[FAIL] PostgreSQL: DOWN"
    mark_failed
    return 1
}

check_redis() {
    local redis_cmd=(redis-cli)

    if [ -n "${REDIS_PASSWORD}" ]; then
        redis_cmd+=( -a "${REDIS_PASSWORD}" )
    fi
    redis_cmd+=( ping )

    if "${COMPOSE[@]}" exec -T redis "${redis_cmd[@]}" 2>/dev/null | grep -q PONG; then
        echo "[OK]   Redis: UP"
        return 0
    fi

    echo "[FAIL] Redis: DOWN"
    mark_failed
    return 1
}

check_service "Spring Boot" "http://localhost:8080/actuator/health"
check_service "Python AI" "http://localhost:8000/health"
check_chroma
check_ollama
check_postgres
check_redis

echo ""
echo "Service URLs:"
echo "  UI:         http://localhost"
echo "  API:        http://localhost:8080"
echo "  Swagger UI: http://localhost:8080/swagger-ui/index.html"
echo "  Python AI:  http://localhost:8000/docs"
echo "  ChromaDB:   http://localhost:8001"
echo "  Ollama:     http://localhost:11434"
echo ""

if [ "${FAILED}" -eq 0 ]; then
    echo "Health check completed: all services are healthy."
    exit 0
fi

echo "Health check completed: ${FAILED} check(s) failed."
exit 1

