
---

## 19. Publicación en PythonAnywhere

El sistema está publicado en una cuenta gratuita (plan Beginner) de PythonAnywhere:

- **Sitio:** https://parquesafari.pythonanywhere.com
- **Repositorio:** https://github.com/Jenna866/parque-safari

El plan gratuito no incluye MySQL, por lo que en el servidor se usa SQLite (`DB_ENGINE=sqlite`). El código es el mismo: el motor de base de datos se elige en el archivo `.env`.

### 19.1 Subir el código

Opción A, archivo comprimido: en la pestaña **Files** se sube `parque-safari.zip` a `/home/USUARIO/` y en una consola **Bash** se ejecuta:

```bash
unzip -q parque-safari.zip
```

Opción B, desde GitHub:

```bash
git clone https://github.com/Jenna866/parque-safari.git
```

### 19.2 Crear el entorno virtual e instalar dependencias

```bash
mkvirtualenv --python=/usr/bin/python3.12 safari
pip install -r ~/parque-safari/requirements.txt
cd ~/parque-safari
```

### 19.3 Crear el archivo `.env` del servidor

El siguiente bloque genera una clave secreta nueva y usa el nombre de la cuenta (`$USER`) para la dirección del sitio:

```bash
cat > .env <<EOF
SECRET_KEY=$(python -c 'import secrets; print(secrets.token_urlsafe(50))')
DEBUG=False
ALLOWED_HOSTS=$USER.pythonanywhere.com
CSRF_TRUSTED_ORIGINS=https://$USER.pythonanywhere.com
DB_ENGINE=sqlite
EOF
```

Con `DEBUG=False` se activan las protecciones de producción definidas en `settings.py`: HTTPS obligatorio, HSTS, cookies seguras y bloqueo de iframes.

### 19.4 Preparar la base de datos y los archivos estáticos

```bash
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py datos_completos
```

`datos_completos` carga los usuarios de demostración, 115 productos y 30 días de ventas cerradas. Su ejecución es opcional.

### 19.5 Configurar la aplicación web (pestaña **Web**)

1. **Add a new web app** → **Manual configuration** → **Python 3.12**.
2. **Source code** y **Working directory:** `/home/USUARIO/parque-safari`.
3. **Virtualenv:** `/home/USUARIO/.virtualenvs/safari`.
4. **Static files:** URL `/static/` → Directory `/home/USUARIO/parque-safari/staticfiles`.
5. **Security:** activar **Force HTTPS**.
6. Reemplazar el contenido del **WSGI configuration file** por:

```python
import os, sys
path = "/home/USUARIO/parque-safari"
if path not in sys.path:
    sys.path.insert(0, path)
os.environ["DJANGO_SETTINGS_MODULE"] = "parque_safari.settings"
from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
```

7. Presionar **Reload** y abrir `https://USUARIO.pythonanywhere.com`.

### 19.6 Actualizar el sitio después de un cambio

Cuando el sitio se instaló desde GitHub (opción B), una actualización se publica con:

```bash
cd ~/parque-safari
git pull
workon safari
python manage.py migrate
python manage.py collectstatic --noinput
```

Luego se presiona **Reload** en la pestaña **Web**.

### 19.7 Mantener el sitio activo

En el plan gratuito, la aplicación web se desactiva si no se renueva. Para mantenerla, se entra a la pestaña **Web** y se presiona **"Run until 1 month from today"**. La renovación no tiene costo y PythonAnywhere envía un correo de aviso una semana antes del vencimiento.
