# Parque Safari — Sistema de ventas y control de jornada

<<<<<<< HEAD
Solución implementada correspondiente a la **Unidad 3 (Implementación de la solución)** de la asignatura **TIHV43 Proyecto Integrado**.
=======
Prototipo correspondiente a la Evaluación 2 de la asignatura **TIHV43 Proyecto Integrado**.
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a

**Equipo:** Jenifer Reyes y Wayans Crespo  
**Sección:** V-FB50-N4-P14-A-C2

---

## 1. Descripción del proyecto

<<<<<<< HEAD
Parque Safari es un sistema web desarrollado con Django para administrar de forma centralizada las ventas, productos, menús por punto de venta, cajas, jornadas, mesas, tickets a cocina/barra, reportes de control y trazabilidad operativa del parque.

### Funcionalidades principales

- **Operación de ventas (POS):** ventas rápidas, pedidos en mesa, cobros con efectivo/tarjeta/consumo interno, cálculo de vuelto, aplicación de convenios tanto en venta rápida como al cobrar pedidos de mesa, y liberación controlada de mesas.
- **Tickets y despacho:** generación automática de tickets para cocina, barra y cliente; panel por estación con control de tiempos de espera y entrega.
- **Control de jornada y caja:** apertura y cierre de jornada, cierre ciego de caja con desglose de billetes y monedas (los cajeros no visualizan el monto esperado ni la diferencia; solo administración accede a la cuadratura completa y protección anti-IDOR).
- **Gestión de cuenta (HU-02):** perfil de usuario autenticado (`/perfil/`) con cambio seguro de contraseña validado bajo criterios NIST SP 800-63B y registro de actividad propia.
- **Mantenedores administrativos:** usuarios y roles (RBAC con RUT único validado), categorías, productos, puntos de venta, mesas (`A1`–`H7`), menús por punto, convenios, clientes internos, comentarios rápidos por producto y puntos de impresión.
- **Reportes y exportación (HU-22, HU-23 y HU-24):** filtro por rango de fechas, KPIs de ventas y tiempos promedio (espera cocina/barra, entrega y permanencia en mesa), comparación interanual, productos más vendidos con total real (`cantidad × precio`), reportes de control (cierres de caja, ventas anuladas y consumos internos) y exportación a CSV con protección contra *CSV Formula Injection*.
- **Auditoría, monitoreo y respaldos (HU-30 y Criterios 3.1.2 / 3.1.4):** historial inmutable en Django Admin, logs con rotación automática (`RotatingFileHandler`), auditoría documental NoSQL opcional (MongoDB / JSON Lines), endpoint de monitoreo `/health/`, comando `manage.py respaldar_bd` y script `scripts/respaldo_mysql.sh`.
=======
Parque Safari es un sistema web desarrollado con Django para administrar las ventas, productos, menús, cajas, jornadas, tickets y mantenedores del parque.

El sistema permite:

- Registrar ventas rápidas.
- Registrar ventas asociadas a mesas.
- Enviar tickets a cocina y barra, en dos pasos: cocina o barra los marca «Listo» y el mesero o el cajero los marca «Entregado».
- Registrar cuánto tiempo se usa cada mesa.
- Gestionar jornadas y cajas.
- Registrar pagos y calcular vuelto.
- Administrar productos y categorías.
- Administrar usuarios y roles.
- Gestionar clientes internos y convenios.
- Gestionar comentarios rápidos de cada producto (por ejemplo, «Sin palta» para el completo).
- Gestionar puntos de impresión.
- Consultar historial de acciones.
- Generar reportes por día o rango de fechas: ventas, productos más vendidos, comparación con el año anterior (misma fecha o mismo día de la semana), tiempos de atención, uso de mesas y reporte de control (cierres de caja, anulaciones, consumo interno y convenios).
- Controlar permisos según el rol del usuario.
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a

---

## 2. Tecnologías utilizadas

<<<<<<< HEAD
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
=======
- Python 3.13 o superior.
- Django 5.2.7.
- MySQL 8.4 como base de datos del sistema (script `parque_safari_mysql.sql`).
- SQLite solo para una revisión rápida local, sin instalar MySQL.
- Bootstrap 5.
- HTML, CSS y JavaScript.
- Chart.js 4.4.1 (incluido en `static/vendor`) para los gráficos de reportes.
- Fluent Emoji estilo Flat de Microsoft (licencia MIT, incluido en `static/img/productos`) para las ilustraciones de los productos.
- `python-dotenv` para variables de entorno.

---

## 3. Requisitos previos

Antes de ejecutar el proyecto se necesita instalar:

- Python 3.13 o superior.
- PowerShell en Windows.
- Git, opcionalmente.
- MySQL únicamente si se utilizará `DB_ENGINE=mysql`.

Verifique la versión de Python:

```powershell
python --version
```

También puede utilizar:

```powershell
py --version
```

---

## 4. Instalación en Windows

Abra PowerShell y ubíquese en la carpeta del proyecto:

```powershell
cd "Parque safari"
```

Cree un entorno virtual:

```powershell
python -m venv .venv
```

Active el entorno virtual:

```powershell
.\.venv\Scripts\Activate.ps1
```

Si PowerShell bloquea la activación, ejecute una vez:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Luego vuelva a activar:

```powershell
.\.venv\Scripts\Activate.ps1
```

Instale las dependencias:

```powershell
python -m pip install -r requirements.txt
```

---

## 5. Configuración del archivo `.env`

El archivo `.env` debe estar en la raíz del proyecto, junto a `manage.py`.

En Windows puede crearlo así:

```powershell
Copy-Item .env.example .env
```

Después abra el archivo:

```powershell
notepad .env
```

Para desarrollo local con SQLite, utilice una configuración similar a esta:

```dotenv
SECRET_KEY=REEMPLAZAR_POR_UNA_CLAVE_PRIVADA
DEBUG=True
ALLOWED_HOSTS=127.0.0.1,localhost
CSRF_TRUSTED_ORIGINS=

DB_ENGINE=sqlite
DB_NAME=db.sqlite3
DB_USER=
DB_PASSWORD=
DB_HOST=127.0.0.1
DB_PORT=3306
```

Debe reemplazar:

```dotenv
SECRET_KEY=REEMPLAZAR_POR_UNA_CLAVE_PRIVADA
```

por una clave secreta real y privada.

Puede generar una clave con:

```powershell
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

El archivo `.env`:

- Se utiliza solamente en el computador local.
- No debe incluirse en el ZIP final.
- No debe publicarse en GitHub.
- No debe compartirse con terceros.

El archivo que sí debe incluirse en la entrega es:

```text
.env.example
```

---

## 6. Preparar la base de datos

Después de crear el archivo `.env`, ejecute:

```powershell
python manage.py migrate
```

Este comando crea las tablas necesarias de Django y de la aplicación.

Para cargar los datos iniciales de demostración:

```powershell
python manage.py datos_demo --limpiar
```

El parámetro `--limpiar` elimina los datos demo anteriores antes de volver a crearlos.

El comando crea:

- Usuarios demo.
- Grupos y roles.
- Productos.
- Categorías.
- Puntos de venta.
- Menús.
- Mesas.
- Convenios.
- Clientes internos.
- Comentarios rápidos.
- Puntos de impresión.
- Datos históricos de ventas.

Para un parque completo (presentación en video), se usa además:

```powershell
python manage.py datos_completos
```

Este comando ejecuta `datos_demo` y agrega productos hasta llegar a 115 en 13 categorías, repartidos en los menús de los 5 puntos de venta del parque (el Restaurante con 58), sin crear puntos de venta ni puntos de impresión nuevos, 17 usuarios, 15 clientes internos, 8 convenios y 30 días de ventas cerradas (con cajas, tickets, mesas y anulaciones), más el mismo período del año anterior para la comparación de los reportes. No modifica la jornada de hoy ni los días que ya tienen jornada, y se puede ejecutar más de una vez sin duplicar datos.

---

## 7. Usuarios y credenciales de demostración

El comando `datos_demo` crea los siguientes usuarios:

| Usuario | Rol | Contraseña |
|---|---|---|
| `admin` | Administrador | `Parque2026.` |
| `cajero1` | Cajero | `Parque2026.` |
| `cajero2` | Cajero | `Parque2026.` |
| `mesero1` | Mesero | `Parque2026.` |
| `mesero2` | Mesero | `Parque2026.` |
| `cocina1` | Cocina | `Parque2026.` |

Estas credenciales son solamente para demostración académica.

En una instalación real se deben cambiar las contraseñas inmediatamente.

---

## 8. Ejecutar el sistema

Inicie el servidor de desarrollo:

```powershell
python manage.py runserver
```

Abra en el navegador:

```text
http://127.0.0.1:8000/
```

La pantalla de inicio de sesión está disponible en:

```text
http://127.0.0.1:8000/login/
```

Para detener el servidor, presione:

```text
Ctrl + C
```

---

## 9. Roles del sistema

### Administrador

Puede:

- Acceder al backoffice.
- Gestionar usuarios y roles.
- Administrar productos.
- Administrar categorías.
- Administrar puntos de venta.
- Administrar mesas.
- Administrar menús.
- Administrar clientes internos.
- Administrar convenios.
- Administrar comentarios rápidos.
- Administrar puntos de impresión.
- Ver reportes.
- Ver historial.
- Abrir y cerrar caja.
- Registrar ventas.

### Cajero

Puede:

- Abrir y cerrar caja.
- Registrar ventas.
- Registrar ventas rápidas.
- Registrar ventas en mesa.
- Cobrar ventas pendientes.
- Consultar ventas de la jornada.
- Ver tickets y marcar como «Entregado» los pedidos de venta rápida que ya están listos.

No puede acceder al mantenimiento administrativo ni a los reportes restringidos.

### Mesero

Puede:

- Registrar pedidos en mesa del Restaurante, sin caja (el cobro lo hace un cajero).
- Consultar mesas.
- Consultar tickets pendientes.
- Revisar el estado de los pedidos (en preparación o listo).
- Marcar como «Entregado» los pedidos en mesa que cocina o barra dejó listos.

No puede abrir ni cerrar caja, aunque escriba la dirección en el navegador.

### Cocina

Puede:

- Consultar tickets de cocina y barra.
- Marcar los pedidos como «Listo» cuando terminan de prepararse.

No puede vender, ver el mapa de mesas ni abrir o cerrar caja.

### Seguridad de acceso

- Después de 5 intentos fallidos seguidos, la cuenta se bloquea por 15 minutos.
- Cada inicio de sesión queda registrado en el historial de acciones.
- Los intentos fallidos quedan registrados en `sistema.log`.
- Cada usuario tiene un RUT único, validado con su dígito verificador.

---

## 10. Estructura principal del proyecto

```text
Parque safari/
│
├── manage.py
├── README.md
├── requirements.txt
├── .env.example
│
├── parque_safari/
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
│
├── ventas/
│   ├── admin.py
│   ├── apps.py
│   ├── context_processors.py
│   ├── decorators.py
│   ├── forms.py
│   ├── models.py
│   ├── signals.py
│   ├── tests.py
│   ├── urls.py
│   ├── views.py
│   │
│   ├── management/
│   │   └── commands/
│   │       ├── datos_demo.py
│   │       └── datos_completos.py
│   │
│   ├── migrations/
│   │
│   └── templates/
│       └── ventas/
│
├── templates/
│   ├── base.html
│   ├── 403.html
│   ├── 404.html
│   ├── 500.html
│   └── registration/
│       └── login.html
│
└── static/
    ├── css/
    ├── js/
    └── vendor/
```

---

## 11. Ejecutar las comprobaciones del proyecto

Para verificar la configuración de Django:

```powershell
python manage.py check
```

Resultado esperado:

```text
System check identified no issues (0 silenced).
```

Para comprobar que no falten migraciones:

```powershell
python manage.py makemigrations --check --dry-run
```

Resultado esperado:

```text
No changes detected
```

Para ejecutar las pruebas automatizadas:

```powershell
python manage.py test ventas
```

Resultado esperado:

```text
Ran 116 tests
OK
```

Las pruebas comprueban, entre otros aspectos:

- Acceso a páginas protegidas.
- Restricciones por rol.
- Protección CSRF.
- Contraseñas cifradas.
- Apertura y cierre de caja.
- Ventas rápidas.
- Ventas en mesa.
- Cobros.
- Anulación de ventas.
- Tickets.
- Acceso de Mesero a tickets.
- Validación de nombres de usuarios.
- Protección contra cantidades extremas.
- Flujo completo de venta.
- Rendimiento básico.
- Bloqueo de la cuenta tras 5 intentos fallidos y desbloqueo a los 15 minutos.
- Registro del inicio de sesión en el historial.
- Mesero y Cocina sin acceso a la caja; Cocina sin acceso al mapa de mesas.
- RUT de usuario válido y no repetido.
- Edición de usuarios.
- Formato de precios en pesos chilenos ($1.200).
- Venta de entradas a juegos solo en la Boletería de juegos, sin tickets de cocina ni barra.
- Cierre de jornada: libera las mesas, cierra los tickets pendientes y el día siguiente parte de cero.
- Aviso al cerrar sesión con la caja abierta.
- Comentarios rápidos asociados a cada producto de elaboración propia.
- Al cobrar una venta en mesa se pregunta si se libera la mesa (por defecto, «Sí»).
- Tickets en dos pasos: solo cocina marca «Listo»; solo el mesero (mesa) o el cajero (venta rápida) marca «Entregado»; no se puede entregar antes de estar listo ni marcar dos veces.
- Registro del uso de cada mesa, también al trasladar un pedido.
- Jornada anterior sin cerrar: no se pueden abrir cajas hasta cerrarla. Cualquier usuario puede tocar «Avisar al administrador» (queda en el historial y el administrador ve quién avisó). El administrador la cierra de una vez: anula sus pedidos pendientes con un motivo (no se cobran en la caja de hoy) y cierra las cajas que quedaron abiertas con el efectivo que cuenta; la diferencia queda en el reporte de control. Las mesas en uso hoy no se modifican.
- Cuenta desactivada: el trabajador sale del sistema en su siguiente clic. Si era cajero y tenía la caja abierta, el administrador recibe un aviso y la cierra él mismo, contando el efectivo, al cerrar la jornada de ese día.
- Tickets y Mesas se actualizan solas cada 10 segundos.
- Cambio de la propia contraseña (enlace en el nombre del usuario) y pruebas de cobertura de los casos de uso y de estrés.
- Reportes: monto de productos más vendidos (precio × cantidad), 29 de febrero, filtro por fechas, mismo día de la semana del año anterior, tiempos y reporte de control.

---

## 12. Base de datos MySQL 8.4

La base de datos del sistema es **MySQL 8.4**. El archivo `parque_safari_mysql.sql`, en la raíz del proyecto, contiene el script completo de creación: tablas, llaves primarias, restricciones únicas y llaves foráneas.

### Crear la base de datos

1. Ejecute el script en MySQL 8.4 (por ejemplo, desde MySQL Workbench o con la consola):

```powershell
mysql -u root -p < parque_safari_mysql.sql
```

2. Cree un usuario para la aplicación:

```sql
CREATE USER 'safari'@'localhost' IDENTIFIED BY 'CAMBIAR_CONTRASEÑA';
GRANT ALL PRIVILEGES ON parque_safari.* TO 'safari'@'localhost';
```

3. Instale el conector de MySQL:

```powershell
python -m pip install -r requirements-mysql.txt
```

4. Configure el `.env`:

```dotenv
DB_ENGINE=mysql
DB_NAME=parque_safari
DB_USER=safari
DB_PASSWORD=CAMBIAR_CONTRASEÑA
DB_HOST=127.0.0.1
DB_PORT=3306
```

5. Registre las migraciones como aplicadas (las tablas ya existen por el script) y cargue los datos demo:

```powershell
python manage.py migrate --fake
python manage.py datos_demo --limpiar
```

Si prefiere que Django cree las tablas, omita el paso 1, cree la base vacía `parque_safari` y ejecute `python manage.py migrate`.

### Revisión rápida sin MySQL

Para revisar el prototipo sin instalar MySQL, deje `DB_ENGINE=sqlite` en el `.env`. Django crea un archivo `db.sqlite3` local con la misma estructura de tablas.

---

## 13. Archivos que no deben incluirse en la entrega

Antes de comprimir el proyecto, elimine:

```text
.env
db.sqlite3
db.sqlite3.backup
sistema.log
__pycache__/
*.pyc
.pytest_cache/
```

No incluya:

- Claves secretas.
- Contraseñas personales.
- Bases de datos con información real.
- Registros de ejecución.
- Archivos temporales.
- Configuraciones personales del editor.
- Entornos virtuales.

El archivo que sí debe incluirse es:

```text
.env.example
```

---

## 14. Limpieza del proyecto en PowerShell

Desde la raíz del proyecto ejecute:

```powershell
Remove-Item .env -Force -ErrorAction SilentlyContinue
Remove-Item db.sqlite3 -Force -ErrorAction SilentlyContinue
Remove-Item db.sqlite3.backup -Force -ErrorAction SilentlyContinue
Remove-Item sistema.log -Force -ErrorAction SilentlyContinue
Remove-Item .pytest_cache -Recurse -Force -ErrorAction SilentlyContinue
```

Elimine las carpetas `__pycache__`:

```powershell
Get-ChildItem -Recurse -Directory -Filter __pycache__ |
    Remove-Item -Recurse -Force
```

Elimine los archivos `.pyc`:

```powershell
Get-ChildItem -Recurse -Include *.pyc |
    Remove-Item -Force
```

No elimine:

```text
ventas/migrations/
```

Las migraciones deben mantenerse dentro del proyecto.

---

## 15. Verificación final antes de comprimir

Ejecute:

```powershell
python manage.py check
```

Luego:

```powershell
python manage.py test ventas
```

Compruebe que no existan archivos prohibidos:

```powershell
Get-ChildItem -Recurse -Force |
    Where-Object {
        $_.Name -eq ".env" -or
        $_.Name -eq "db.sqlite3" -or
        $_.Name -eq "db.sqlite3.backup" -or
        $_.Name -eq "sistema.log" -or
        $_.Name -eq "__pycache__" -or
        $_.Extension -eq ".pyc"
    }
```

El resultado debe estar vacío.

Verifique que exista:

```text
.env.example
```

---

## 16. Crear el archivo ZIP final

Después de limpiar el proyecto, comprima únicamente la carpeta del proyecto:

```text
Parque safari/
```

El ZIP final puede llamarse:

```text
ParqueSafari_EVA2_Entrega.zip
```

El ZIP debe contener como mínimo:

```text
manage.py
README.md
requirements.txt
.env.example
parque_safari/
ventas/
templates/
static/
```

---

## 17. Inicio rápido para el evaluador

El evaluador puede ejecutar:

```powershell
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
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

<<<<<<< HEAD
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
=======
Luego debe abrir:

```text
http://127.0.0.1:8000/
```

Credenciales demo:

```text
Usuario: admin
Contraseña: Parque2026.
```

También puede probar:

```text
Usuario: mesero2
Contraseña: Parque2026.
```

para comprobar el acceso de un Mesero a los tickets.

---

## 18. Estado de la revisión

El proyecto fue verificado con:

```text
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test ventas
```

<<<<<<< HEAD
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
=======
Resultados esperados:

```text
System check identified no issues.
No changes detected.
Ran 116 tests
OK
```
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
