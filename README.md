# Parque Safari — Sistema de ventas y control de jornada

Solución implementada correspondiente a la **Unidad 3 (Implementación de la solución)** de la asignatura **TIHV43 Proyecto Integrado**.

**Equipo:** Jenifer Reyes y Wayans Crespo  
**Sección:** V-FB50-N4-P14-A-C2

---

## 1. Descripción del proyecto

Parque Safari es un sistema web desarrollado con Django para administrar de forma centralizada las ventas, productos, menús por punto de venta, cajas, jornadas, mesas, tickets a cocina/barra, reportes de control y trazabilidad operativa del parque.

### Funcionalidades principales

- **Operación de ventas (POS):** ventas rápidas, pedidos en mesa, cobros con efectivo/tarjeta/consumo interno, cálculo de vuelto, aplicación de convenios tanto en venta rápida como al cobrar pedidos de mesa, y liberación controlada de mesas.
- **Tickets y despacho:** generación automática de tickets para cocina, barra y cliente; panel por estación con control de tiempos de espera y entrega.
- **Control de jornada y caja:** apertura y cierre de jornada, cierre ciego de caja con desglose de billetes y monedas (los cajeros no visualizan el monto esperado ni la diferencia; solo administración accede a la cuadratura completa y protección anti-IDOR).
- **Gestión de cuenta (HU-02):** perfil de usuario autenticado (`/perfil/`) con cambio seguro de contraseña validado bajo criterios NIST SP 800-63B y registro de actividad propia.
- **Mantenedores administrativos:** usuarios y roles (RBAC con RUT único validado), categorías, productos, puntos de venta, mesas (`A1`–`H7`), menús por punto, convenios, clientes internos, comentarios rápidos por producto y puntos de impresión.
- **Reportes y exportación (HU-22, HU-23 y HU-24):** filtro por rango de fechas, KPIs de ventas y tiempos promedio (espera cocina/barra, entrega y permanencia en mesa), comparación interanual, productos más vendidos con total real (`cantidad × precio`), reportes de control (cierres de caja, ventas anuladas y consumos internos) y exportación a CSV con protección contra *CSV Formula Injection*.
- **Auditoría, monitoreo y respaldos (HU-30 y Criterios 3.1.2 / 3.1.4):** historial inmutable en Django Admin, logs con rotación automática (`RotatingFileHandler`), auditoría documental NoSQL opcional (MongoDB / JSON Lines), endpoint de monitoreo `/health/`, comando `manage.py respaldar_bd` y script `scripts/respaldo_mysql.sh`.

---

## 2. Tecnologías utilizadas

- **Backend:** Python 3.12 / 3.13+, Django 5.2.7 LTS, Gunicorn 23, WhiteNoise 6.9.
- **Base de datos relacional:** MySQL 8.4 LTS (`parque_safari_mysql.sql`, 22 tablas en InnoDB/UTF8MB4) y SQLite como alternativa local de revisión rápida.
- **Base de datos NoSQL complementaria (opcional):** MongoDB 7 / MongoDB Atlas (`ventas/nosql_audit.py` y `nosql/esquema_mongodb.json`) para réplica documental de auditoría operativa.
- **Frontend:** Bootstrap 5 (local en `static/vendor/`), HTML5, CSS3 (`safari.css`), JavaScript vanilla (`pos.js`) y Chart.js 4.
- **Despliegue:** Docker (`Dockerfile`) y Docker Compose (`docker-compose.yml`).

---

## 3. Inicio rápido en local (Windows PowerShell / Linux / macOS)

### Windows (PowerShell)

```powershell
cd "Parque safari"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python manage.py migrate
python manage.py datos_demo --limpiar
python manage.py check
python manage.py test ventas
python manage.py runserver
```

### Linux / macOS

```bash
cd "Parque safari"
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py datos_demo --limpiar
python manage.py check
python manage.py test ventas
python manage.py runserver
```

Luego abra en el navegador:

- Sistema principal: `http://127.0.0.1:8000/`
- Inicio de sesión: `http://127.0.0.1:8000/login/`
- Chequeo de salud (monitoreo): `http://127.0.0.1:8000/health/`

> Si PowerShell bloquea la activación del entorno virtual, ejecute una vez:
> `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`

---

## 4. Despliegue productivo con Docker (MySQL 8.4 LTS + Gunicorn + WhiteNoise)

El proyecto incluye `Dockerfile`, `entrypoint.sh` y `docker-compose.yml` listos para levantar el sistema en un entorno tipo producción (3 workers Gunicorn, usuario sin privilegios `safari`, `HEALTHCHECK` contra `/health/`, archivos estáticos servidos por WhiteNoise y MySQL 8.4 LTS persistente).

### Opción A: Estándar (Django + MySQL 8.4 LTS)

```bash
cp .env.example .env
# Edite .env y defina una SECRET_KEY real y contraseñas seguras
docker compose up -d --build
```

### Opción B: Con auditoría documental NoSQL (Django + MySQL 8.4 LTS + MongoDB 7)

Defina `MONGO_URI=mongodb://mongo:27017/` en `.env` y levante con el perfil `nosql`:

```bash
docker compose --profile nosql up -d --build
```

Verifique el estado del servicio:

```bash
curl http://127.0.0.1:8000/health/
```

Respuesta esperada (`HTTP 200`):

```json
{"status": "ok", "service": "parque-safari", "database": "ok", "timestamp": "..."}
```

---

## 5. Configuración del archivo `.env`

Copie `.env.example` a `.env` en la raíz del proyecto (junto a `manage.py`) y genere una `SECRET_KEY` privada:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Variables principales:

| Variable | Descripción | Valor por defecto |
|---|---|---|
| `SECRET_KEY` | Clave criptográfica privada de Django | *(obligatoria en producción)* |
| `DEBUG` | Modo depuración (`False` en producción) | `True` |
| `ALLOWED_HOSTS` | Dominios/IPs permitidos separados por coma | `127.0.0.1,localhost` |
| `CSRF_TRUSTED_ORIGINS` | Orígenes HTTPS/HTTP confiables para formularios | *(vacío)* |
| `SECURE_SSL_REDIRECT` | Redirección HTTPS cuando `DEBUG=False` | `True` |
| `DB_ENGINE` | `sqlite` (revisión rápida) o `mysql` (producción) | `sqlite` |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | Credenciales de conexión MySQL 8.4 | `db.sqlite3` |
| `MONGO_URI`, `MONGO_DB` | Conexión opcional a MongoDB / MongoDB Atlas | *(vacío)* |
| `AUDIT_JSONL_PATH` | Ruta opcional de auditoría documental JSON Lines | *(vacío)* |

> El archivo `.env` **nunca** debe incluirse en repositorios Git ni en el ZIP de entrega; solo debe incluirse `.env.example`.

---

## 6. Usuarios y credenciales de demostración

El comando `python manage.py datos_demo --limpiar` crea los siguientes usuarios de prueba:

| Usuario | Rol | Contraseña |
|---|---|---|
| `admin` | Administrador | `Parque2026.` |
| `cajero1` | Cajero | `Parque2026.` |
| `cajero2` | Cajero | `Parque2026.` |
| `mesero1` | Mesero | `Parque2026.` |
| `mesero2` | Mesero | `Parque2026.` |
| `cocina1` | Cocina | `Parque2026.` |

En una instalación real estas cuentas demo deben desactivarse o cambiar su contraseña desde `/perfil/contrasena/`.

---

## 7. Roles y controles de seguridad implementados

- **RBAC estricto:** 4 roles (`Administrador`, `Cajero`, `Mesero`, `Cocina`) aplicados en cada vista y plantilla (incluyendo el despacho de tickets y bloqueo de cobro para Mesero).
- **Protección contra fuerza bruta:** bloqueo automático de cuenta tras 5 intentos fallidos durante 15 minutos, con registro en `sistema.log`.
- **Política de contraseñas (NIST SP 800-63B):** validación en creación/edición de usuarios y en cambio de contraseña propio (`/perfil/contrasena/`), hash PBKDF2-SHA256.
- **Cierre ciego y anti-IDOR:** el cajero solo ve su monto contado; no puede consultar cierres de otros usuarios ni conocer la diferencia de cuadratura.
- **Auditoría inmutable:** `HistorialAccion` en Django Admin es estrictamente de solo lectura (sin creación, edición ni borrado manual) y puede replicarse en MongoDB / JSONL.
- **Prevención de inyecciones:** ORM parametrizado (SQLi), escape HTML explícito en `static/js/pos.js` (XSS), tokens CSRF, límite de denominaciones en cierre de caja y neutralización de fórmulas en CSV (`_sanitizar_csv`).

---

## 8. Base de datos MySQL 8.4 y respaldos (HU-30)

### Instalación manual en MySQL 8.4

```bash
mysql -u root -p < parque_safari_mysql.sql
python -m pip install -r requirements-mysql.txt
# Configure DB_ENGINE=mysql en .env
python manage.py migrate --fake
python manage.py datos_demo --limpiar
```

### Respaldos automatizados

1. **Respaldo lógico portable (SQLite o MySQL) vía Django:**

```bash
python manage.py respaldar_bd
```

Genera un respaldo JSON verificado en `backups/respaldo_parque_safari_YYYYMMDD_HHMMSS.json`.

2. **Respaldo diario comprimido en servidor MySQL 8.4 (Linux/cron):**

```bash
DB_USER=safari DB_PASSWORD=clave ./scripts/respaldo_mysql.sh
```

Genera un volcado `.sql.gz` consistente (`--single-transaction`) y mantiene retención automática de 14 días.

---

## 9. Verificación y pruebas automatizadas

Ejecute las comprobaciones oficiales antes de cualquier despliegue o entrega:

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test ventas
```

Resultado esperado:

```text
System check identified no issues (0 silenced).
No changes detected
Ran 72 tests
OK
```

La suite cubre **72 pruebas automatizadas** (55 de Evaluación 2 + 17 nuevas de Unidad 3): seguridad y control de acceso, cierre ciego y anti-IDOR, HU-02 perfil y contraseñas NIST, aplicación de convenios en cobro de mesas, cálculo real de productos más vendidos, reportes de control HU-24, exportación CSV segura, filtros de ventas e historial, inmutabilidad de auditoría, respaldo lógico `respaldar_bd`, auditoría NoSQL JSONL, manejo de años bisiestos, endpoint `/health/` y rendimiento de consultas ORM.

---

## 10. Estructura del proyecto

```text
Parque safari/
├── manage.py
├── README.md
├── Dockerfile
├── docker-compose.yml
├── entrypoint.sh
├── .dockerignore
├── .gitignore
├── .env.example
├── requirements.txt
├── requirements-mysql.txt
├── requirements-prod.txt
├── parque_safari_mysql.sql
├── nosql/
│   └── esquema_mongodb.json
├── scripts/
│   └── respaldo_mysql.sh
├── parque_safari/
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
├── ventas/
│   ├── admin.py
│   ├── context_processors.py
│   ├── decorators.py
│   ├── forms.py
│   ├── models.py
│   ├── nosql_audit.py
│   ├── signals.py
│   ├── tests.py
│   ├── urls.py
│   ├── views.py
│   ├── management/commands/
│   │   ├── datos_demo.py
│   │   └── respaldar_bd.py
│   ├── migrations/
│   └── templates/ventas/
├── templates/
└── static/
```

---

## 11. Higiene antes de comprimir la entrega

No incluya en el archivo ZIP: `.env`, `db.sqlite3`, `db.sqlite3.backup`, `sistema.log`, `backups/`, `logs/`, `staticfiles/`, `.venv/`, `__pycache__/`, `*.pyc`, `.vscode/`.  
Conserve siempre `.env.example` y `ventas/migrations/`.
