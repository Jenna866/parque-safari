#!/usr/bin/env bash
# =====================================================================
# Parque Safari · Respaldo automático de MySQL 8.4 LTS (HU-30)
# Genera un volcado SQL comprimido y conserva los últimos 14 días.
#
# Ejemplo de ejecución manual:
#   DB_USER=safari DB_PASSWORD=clave ./scripts/respaldo_mysql.sh
#
# Ejemplo en cron (todos los días a las 23:30):
#   30 23 * * * /ruta/al/proyecto/scripts/respaldo_mysql.sh >> /var/log/parque_safari_backup.log 2>&1
# =====================================================================
set -euo pipefail

DB_HOST="${DB_HOST:-127.0.0.1}"
DB_PORT="${DB_PORT:-3306}"
DB_NAME="${DB_NAME:-parque_safari}"
DB_USER="${DB_USER:-safari}"
DB_PASSWORD="${DB_PASSWORD:-}"
BACKUP_DIR="${BACKUP_DIR:-./backups}"
RETENCION_DIAS="${RETENCION_DIAS:-14}"

mkdir -p "${BACKUP_DIR}"
FECHA="$(date +%Y%m%d_%H%M%S)"
ARCHIVO="${BACKUP_DIR}/${DB_NAME}_${FECHA}.sql.gz"

MYSQL_PWD="${DB_PASSWORD}" mysqldump \
    --host="${DB_HOST}" \
    --port="${DB_PORT}" \
    --user="${DB_USER}" \
    --single-transaction \
    --routines \
    --triggers \
    --default-character-set=utf8mb4 \
    "${DB_NAME}" | gzip > "${ARCHIVO}"

echo "[$(date '+%Y-%m-%d %H:%M:%S')] Respaldo creado: ${ARCHIVO}"

find "${BACKUP_DIR}" -type f -name "${DB_NAME}_*.sql.gz" -mtime "+${RETENCION_DIAS}" -delete
