#!/usr/bin/env bash
set -euo pipefail

if [ "${DB_ENGINE:-sqlite}" = "mysql" ]; then
    echo "Esperando conexión con MySQL en ${DB_HOST:-db}:${DB_PORT:-3306}..."
    python - <<'PY'
import os, socket, time, sys
host = os.getenv("DB_HOST", "db")
port = int(os.getenv("DB_PORT", "3306"))
for intento in range(30):
    try:
        with socket.create_connection((host, port), timeout=2):
            print("MySQL disponible.")
            sys.exit(0)
    except OSError:
        time.sleep(2)
print("No se pudo conectar con MySQL a tiempo.", file=sys.stderr)
sys.exit(1)
PY
fi

echo "Aplicando migraciones de base de datos..."
python manage.py migrate --noinput

echo "Recopilando archivos estáticos..."
python manage.py collectstatic --noinput

if [ "${CARGAR_DEMO:-false}" = "true" ]; then
    echo "Cargando datos de demostración..."
    python manage.py datos_demo
fi

echo "Iniciando servidor WSGI Gunicorn (3 workers)..."
exec gunicorn parque_safari.wsgi:application \
    --bind 0.0.0.0:8000 \
    --workers "${GUNICORN_WORKERS:-3}" \
    --timeout 60 \
    --access-logfile - \
    --error-logfile -
