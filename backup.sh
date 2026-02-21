#!/bin/bash


set -e

BACKUP_DIR="./backups"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_NAME="customai_backup_${TIMESTAMP}"

echo "Starting backup: ${BACKUP_NAME}"

mkdir -p "${BACKUP_DIR}/${BACKUP_NAME}"

echo "Backing up PostgreSQL..."
docker-compose exec -T postgres pg_dump -U customai_user customai > "${BACKUP_DIR}/${BACKUP_NAME}/postgres.sql"

echo "Backing up storage..."
cp -r storage/documents "${BACKUP_DIR}/${BACKUP_NAME}/" 2>/dev/null || true

echo "Backing up configuration..."
cp .env "${BACKUP_DIR}/${BACKUP_NAME}/.env.backup" 2>/dev/null || true

echo "Creating archive..."
cd "${BACKUP_DIR}"
tar -czf "${BACKUP_NAME}.tar.gz" "${BACKUP_NAME}"
rm -rf "${BACKUP_NAME}"

echo "Backup completed: ${BACKUP_DIR}/${BACKUP_NAME}.tar.gz"

ls -t *.tar.gz | tail -n +8 | xargs -r rm --
echo "Cleaned old backups"