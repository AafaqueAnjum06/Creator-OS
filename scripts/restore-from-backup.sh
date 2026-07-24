#!/bin/bash
set -euo pipefail

# Restore PostgreSQL database from the automated backup container.
#
# Usage:
#   ./scripts/restore-from-backup.sh                     # latest backup
#   ./scripts/restore-from-backup.sh <filename.sql.gz>   # specific backup

BACKUP_DIR="postgres_backups"

if [ -n "${1:-}" ]; then
    BACKUP_FILE="$1"
else
    BACKUP_FILE=$(docker compose -f docker-compose.prod.yml exec postgres-backup \
        ls -t /backups/latest/ 2>/dev/null | head -1)
    if [ -z "$BACKUP_FILE" ]; then
        echo "No backups found in /backups/latest/."
        echo "Usage: $0 <filename.sql.gz>"
        echo "       $0                          (restore latest)"
        exit 1
    fi
    echo "Latest backup: $BACKUP_FILE"
fi

echo "WARNING: This will OVERWRITE the current database. Type 'yes' to confirm:"
read -r CONFIRM
if [ "$CONFIRM" != "yes" ]; then
    echo "Aborted."
    exit 1
fi

echo "Restoring from $BACKUP_FILE ..."
docker compose -f docker-compose.prod.yml exec -T postgres-backup \
    gunzip -c "/backups/latest/$BACKUP_FILE" | \
    docker compose -f docker-compose.prod.yml exec -T postgres \
        psql -U "${POSTGRES_USER:-creator}" -d "${POSTGRES_DB:-creator_analytics}"

echo "Restore complete."
echo "Run 'alembic upgrade head' if schema changes are pending."
