import os
from pathlib import Path

from dotenv import load_dotenv

# -------------------------------------------------------------------
# Rutas del proyecto
# -------------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

# -------------------------------------------------------------------
# Variables de entorno
# -------------------------------------------------------------------

# El archivo .env vive en la raíz del proyecto (junto a manage.py).
load_dotenv(BASE_DIR / ".env")

SECRET_KEY = os.getenv(
    "SECRET_KEY",
    "django-insecure-clave-solo-para-desarrollo",
)

DEBUG = os.getenv(
    "DEBUG",
    "True",
).lower() == "true"

ALLOWED_HOSTS = [
    host.strip()
    for host in os.getenv(
        "ALLOWED_HOSTS",
        "127.0.0.1,localhost",
    ).split(",")
    if host.strip()
]

CSRF_TRUSTED_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CSRF_TRUSTED_ORIGINS",
        "",
    ).split(",")
    if origin.strip()
]

# -------------------------------------------------------------------
# Aplicaciones instaladas
# -------------------------------------------------------------------

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "ventas.apps.VentasConfig",
]

# -------------------------------------------------------------------
# Middleware
# -------------------------------------------------------------------

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

<<<<<<< HEAD
try:
    import whitenoise  # noqa: F401

    MIDDLEWARE.insert(1, "whitenoise.middleware.WhiteNoiseMiddleware")
except ImportError:
    pass

=======
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
# -------------------------------------------------------------------
# Configuración principal
# -------------------------------------------------------------------

ROOT_URLCONF = "parque_safari.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [
            BASE_DIR / "templates",
        ],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "ventas.context_processors.estado_operativo",
            ],
            "builtins": [
                "ventas.templatetags.formato",
                "ventas.templatetags.iconos",
            ],
        },
    },
]

WSGI_APPLICATION = "parque_safari.wsgi.application"

# -------------------------------------------------------------------
# Base de datos
# -------------------------------------------------------------------
# El prototipo funciona con SQLite (sin instalación adicional).
<<<<<<< HEAD
# Si se define DB_ENGINE=mysql en el .env, se usa MySQL 8.0,
=======
# Si se define DB_ENGINE=mysql en el .env, se usa MySQL 8.4,
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
# que es el motor declarado para el modelo físico del informe.

if os.getenv("DB_ENGINE") == "mysql":
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.mysql",
            "NAME": os.getenv("DB_NAME", "parque_safari"),
            "USER": os.getenv("DB_USER", "safari"),
            "PASSWORD": os.getenv("DB_PASSWORD", ""),
            "HOST": os.getenv("DB_HOST", "127.0.0.1"),
            "PORT": os.getenv("DB_PORT", "3306"),
            "OPTIONS": {
                "charset": "utf8mb4",
                "init_command": "SET sql_mode='STRICT_TRANS_TABLES'",
            },
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

# -------------------------------------------------------------------
# Validación de contraseñas
# -------------------------------------------------------------------

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "UserAttributeSimilarityValidator"
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "MinimumLengthValidator"
        ),
        "OPTIONS": {"min_length": 8},
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "CommonPasswordValidator"
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "NumericPasswordValidator"
        ),
    },
]

# -------------------------------------------------------------------
# Idioma, país y zona horaria
# -------------------------------------------------------------------

LANGUAGE_CODE = "es-cl"

TIME_ZONE = "America/Santiago"

USE_I18N = True

USE_TZ = True

# -------------------------------------------------------------------
# Archivos estáticos
# -------------------------------------------------------------------

STATIC_URL = "static/"

STATICFILES_DIRS = [
    BASE_DIR / "static",
]

STATIC_ROOT = BASE_DIR / "staticfiles"

# -------------------------------------------------------------------
# Claves primarias automáticas
# -------------------------------------------------------------------

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# -------------------------------------------------------------------
# Autenticación
# -------------------------------------------------------------------

LOGIN_URL = "/login/"

LOGIN_REDIRECT_URL = "/"

LOGOUT_REDIRECT_URL = "/login/"

# -------------------------------------------------------------------
# Sesiones
# -------------------------------------------------------------------

# La sesión dura 15 minutos.
SESSION_COOKIE_AGE = 900

# Cada solicitud válida renueva el tiempo de la sesión.
SESSION_SAVE_EVERY_REQUEST = True

# Evita que JavaScript lea la cookie de sesión.
SESSION_COOKIE_HTTPONLY = True

# En desarrollo local no se exige HTTPS.
SESSION_COOKIE_SECURE = not DEBUG

# -------------------------------------------------------------------
# Protección CSRF
# -------------------------------------------------------------------

CSRF_COOKIE_HTTPONLY = False

CSRF_COOKIE_SECURE = not DEBUG

CSRF_USE_SESSIONS = False

# -------------------------------------------------------------------
# Configuración de seguridad para producción
# -------------------------------------------------------------------

if not DEBUG:
<<<<<<< HEAD
    SECURE_SSL_REDIRECT = (
        os.getenv("SECURE_SSL_REDIRECT", "True").lower() == "true"
    )
=======
    SECURE_SSL_REDIRECT = True
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a

    SECURE_HSTS_SECONDS = 31536000

    SECURE_HSTS_INCLUDE_SUBDOMAINS = True

    SECURE_HSTS_PRELOAD = True

    SECURE_CONTENT_TYPE_NOSNIFF = True

    SECURE_REFERRER_POLICY = "same-origin"

    X_FRAME_OPTIONS = "DENY"

    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https" )

# -------------------------------------------------------------------
<<<<<<< HEAD
# Auditoría documental NoSQL opcional (MongoDB / JSONL, Criterio 3.1.2)
# -------------------------------------------------------------------

MONGO_URI = os.getenv("MONGO_URI", "").strip()

MONGO_DB = os.getenv("MONGO_DB", "parque_safari_audit").strip()

AUDIT_JSONL_PATH = os.getenv("AUDIT_JSONL_PATH", "").strip()

# -------------------------------------------------------------------
=======
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
# Mensajes de Django
# -------------------------------------------------------------------

MESSAGE_TAGS = {
    40: "error",
}

# -------------------------------------------------------------------
# Registro de eventos
# -------------------------------------------------------------------

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
<<<<<<< HEAD
    "formatters": {
        "estandar": {
            "format": "[{asctime}] {levelname} {name}: {message}",
            "style": "{",
        },
    },
    "handlers": {
        "archivo": {
            "class": "logging.handlers.RotatingFileHandler",
            "filename": BASE_DIR / "sistema.log",
            "maxBytes": 5 * 1024 * 1024,
            "backupCount": 3,
            "encoding": "utf-8",
            "formatter": "estandar",
        },
        "consola": {
            "class": "logging.StreamHandler",
            "formatter": "estandar",
=======
    "handlers": {
        "archivo": {
            "class": "logging.FileHandler",
            "filename": BASE_DIR / "sistema.log",
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
        },
    },
    "loggers": {
        "ventas": {
<<<<<<< HEAD
            "handlers": ["archivo", "consola"],
            "level": "INFO",
            "propagate": False,
        },
    },
}
=======
            "handlers": ["archivo"],
            "level": "INFO",
        },
    },
}
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
