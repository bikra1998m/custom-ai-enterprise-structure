#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "${ROOT_DIR}"

if [ "$#" -lt 1 ]; then
    echo "Usage: ./restore.sh <backup_file.tar.gz>"
    exit 1
fi

BACKUP_FILE="$1"
if [ ! -f "${BACKUP_FILE}" ]; then
    echo "Backup file not found: ${BACKUP_FILE}"
    exit 1
fi

if docker compose version >/dev/null 2>&1; then
    COMPOSE=(docker compose)
elif command -v docker-compose >/dev/null 2>&1; then
    COMPOSE=(docker-compose)
else
    echo "Docker Compose command not found"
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

RESTORE_DIR="$(mktemp -d)"
cleanup() {
    rm -rf "${RESTORE_DIR}"
}
trap cleanup EXIT

echo "Restoring from: ${BACKUP_FILE}"
echo "Extracting archive..."
tar -xzf "${BACKUP_FILE}" -C "${RESTORE_DIR}"

SQL_FILE="$(find "${RESTORE_DIR}" -type f -name 'postgres.sql' | head -n 1 || true)"
if [ -z "${SQL_FILE}" ]; then
    echo "No postgres.sql found in backup archive."
    exit 1
fi

echo "Starting PostgreSQL service if needed..."
"${COMPOSE[@]}" up -d postgres >/dev/null

echo -n "Waiting for PostgreSQL to be ready"
for _ in $(seq 1 60); do
    if "${COMPOSE[@]}" exec -T postgres pg_isready -U "${POSTGRES_USER}" -d "${POSTGRES_DB}" >/dev/null 2>&1; then
        echo ""
        break
    fi
    echo -n "."
    sleep 2
done

if ! "${COMPOSE[@]}" exec -T postgres pg_isready -U "${POSTGRES_USER}" -d "${POSTGRES_DB}" >/dev/null 2>&1; then
    echo ""
    echo "PostgreSQL is not ready. Aborting restore."
    exit 1
fi

echo "Resetting database schema..."
"${COMPOSE[@]}" exec -T postgres psql -U "${POSTGRES_USER}" -d "${POSTGRES_DB}" -c "DROP SCHEMA public CASCADE; CREATE SCHEMA public;" >/dev/null

echo "Restoring PostgreSQL data..."
"${COMPOSE[@]}" exec -T postgres psql -U "${POSTGRES_USER}" -d "${POSTGRES_DB}" < "${SQL_FILE}"

restore_dir_if_exists() {
    local source_name="$1"
    local target_dir="$2"
    local source_dir

    source_dir="$(find "${RESTORE_DIR}" -type d -name "${source_name}" | head -n 1 || true)"
    if [ -z "${source_dir}" ]; then
        return 0
    fi

    mkdir -p "${target_dir}"
    cp -R "${source_dir}/." "${target_dir}/"
    echo "Restored ${source_name} -> ${target_dir}"
}

echo "Restoring storage files..."
restore_dir_if_exists "documents" "${ROOT_DIR}/storage/documents"
restore_dir_if_exists "embeddings" "${ROOT_DIR}/storage/embeddings"
restore_dir_if_exists "trained-models" "${ROOT_DIR}/storage/trained-models"

echo "Restore completed successfully."

