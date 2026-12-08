# =====================================================================
# Parque Safari · Dockerfile de producción (TIHV43 Unidad 3)
# Python 3.12 + Django 5.2 LTS + Gunicorn + WhiteNoise + MySQL 8.4
# =====================================================================
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Dependencias del sistema para compilar mysqlclient y chequeo de salud.
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    default-libmysqlclient-dev \
    pkg-config \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt requirements-mysql.txt requirements-prod.txt ./
RUN pip install --upgrade pip && pip install -r requirements-prod.txt

COPY . .

# Usuario sin privilegios de administrador (buena práctica de seguridad).
RUN useradd --create-home --shell /bin/bash safari \
    && mkdir -p /app/staticfiles /app/backups /app/logs \
    && chmod +x /app/entrypoint.sh \
    && chown -R safari:safari /app

USER safari

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD curl -fsS http://127.0.0.1:8000/health/ || exit 1

ENTRYPOINT ["/app/entrypoint.sh"]
