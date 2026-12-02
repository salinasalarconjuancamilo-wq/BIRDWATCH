"""
Configuración del proyecto BIRDWATCH.
Aves de San Antonio del Tequendama, Cundinamarca, Colombia.
"""
from pathlib import Path
import os
from urllib.parse import unquote, urlparse

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent


def _cargar_env(ruta):
    """Carga variables desde ``.env`` sin dependencias externas.

    Permite configurar DATABASE_URL, SMTP, etc. editando un solo archivo
    local (que está en .gitignore). Las variables ya definidas en el sistema
    tienen prioridad; las comillas simples/dobles se eliminan.
    """
    if not ruta.is_file():
        return
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#") or "=" not in linea:
            continue
        clave, valor = linea.split("=", 1)
        clave = clave.strip()
        valor = valor.strip()
        if len(valor) >= 2 and valor[0] == valor[-1] and valor[0] in "'\"":
            valor = valor[1:-1]
        os.environ.setdefault(clave, valor)


_cargar_env(BASE_DIR / ".env")

# Nota de seguridad: en un despliegue real nunca uses SECRET_KEY por defecto.
SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY",
    "django-insecure-birdwatch-san-antonio-del-tequendama-cambiar-en-produccion",
)

# Seguridad: DEBUG se desactiva por defecto. Solo se activa de forma explícita
# para desarrollo local con DJANGO_DEBUG=1 (nunca en un despliegue real).
DEBUG = os.environ.get("DJANGO_DEBUG", "0").strip().lower() in {
    "1", "true", "yes", "on"
}

# En producción define DJANGO_ALLOWED_HOSTS="birdwatch.example.com,www.example.com".
# Sin configuración solo se atienden los hosts locales.
_hosts_configurados = [
    host.strip()
    for host in os.environ.get("DJANGO_ALLOWED_HOSTS", "").split(",")
    if host.strip()
]
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "[::1]", *_hosts_configurados]

# El límite de carga de Django (2.5 MB por defecto) se captura en el middleware
# y en la vista de comentarios para responder con un mensaje controlado.

# Orígenes adicionales confiables para CSRF, separados por comas en la
# variable de entorno DJANGO_CSRF_ORIGINS (por ejemplo
# "https://birdwatch.example.com,http://192.168.1.20:3000").
CSRF_TRUSTED_ORIGINS = [
    origen.strip()
    for origen in os.environ.get("DJANGO_CSRF_ORIGINS", "").split(",")
    if origen.strip()
]

# ------------------------------------------------------------------ Aplicaciones
INSTALLED_APPS = [
    # Apps del proyecto primero: así sus comandos (runserver, preparar…)
    # tienen prioridad sobre los de django.contrib.staticfiles.
    "core",
    "aves",
    "contenido",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
]

MIDDLEWARE = [
    # Convierte peticiones excesivamente grandes en una respuesta 400 segura.
    "birdwatch.middleware.LimiteCargaMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "birdwatch.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "plantillas"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                # Identidad del sitio, frase inspiradora y redes sociales.
                "birdwatch.context_processors.datos_sitio",
            ],
        },
    },
]

WSGI_APPLICATION = "birdwatch.wsgi.application"

# ------------------------------------------------------------------ Base de datos
# BirdWatch funciona ÚNICAMENTE con PostgreSQL. No hay modo SQLite.
# Por defecto apunta al PostgreSQL local del equipo (servicio del sistema,
# puerto 5432). Se puede sobreescribir con la variable de entorno DATABASE_URL:
#   set DATABASE_URL=postgres://usuario:clave@servidor:5432/basedatos
DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgres://birdwatch:birdwatch@localhost:5432/birdwatch"
).strip()

_u = urlparse(DATABASE_URL)
if _u.scheme not in {"postgres", "postgresql"}:
    raise ImproperlyConfigured(
        "DATABASE_URL debe ser una URL de PostgreSQL, por ejemplo "
        "postgres://usuario:clave@localhost:5432/birdwatch. "
        f"Valor recibido: {DATABASE_URL!r}"
    )

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": unquote(_u.path.lstrip("/")) or "birdwatch",
        "USER": unquote(_u.username or "") or "birdwatch",
        "PASSWORD": unquote(_u.password or ""),
        "HOST": _u.hostname or "localhost",
        "PORT": _u.port or 5432,
        "CONN_MAX_AGE": 60,
    }
}

# ------------------------------------------------------------------ Autenticación
LOGIN_URL = "/entrar/"
LOGIN_REDIRECT_URL = "/identificar/"
LOGOUT_REDIRECT_URL = "/"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# ------------------------------------------------------------------ Internacionalización
LANGUAGE_CODE = "es-co"
TIME_ZONE = "America/Bogota"
USE_I18N = True
USE_TZ = True

# ------------------------------------------------------------------ Archivos estáticos
STATIC_URL = "/estaticos/"
STATICFILES_DIRS = [BASE_DIR / "estaticos"]
STATIC_ROOT = BASE_DIR / "estaticos-compilados"

# ------------------------------------------------------------------ Archivos subidos
# Fotos de avistamientos y noticias. En produccion servirl con el servidor web.
MEDIA_URL = "/medios/"
MEDIA_ROOT = BASE_DIR / "medios"
DATA_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024  # 5 MB
FILE_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024  # 5 MB

# ------------------------------------------------------------------ Correo electrónico
# Configuración mediante variables de entorno o el archivo local `.env`.
# Si defines EMAIL_HOST, el backend SMTP se activa automáticamente; si no,
# los mensajes se imprimen en la consola (modo desarrollo).
EMAIL_HOST = os.environ.get("EMAIL_HOST", "").strip()
EMAIL_PORT = int(os.environ.get("EMAIL_PORT", "587"))
EMAIL_HOST_USER = os.environ.get("EMAIL_HOST_USER", "").strip()
EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_SSL = os.environ.get("EMAIL_USE_SSL", "0") == "1"
EMAIL_USE_TLS = os.environ.get("EMAIL_USE_TLS", "1") == "1" and not EMAIL_USE_SSL
EMAIL_TIMEOUT = int(os.environ.get("EMAIL_TIMEOUT", "20"))

_BACKEND_SMTP = "django.core.mail.backends.smtp.EmailBackend"
_BACKEND_CONSOLA = "django.core.mail.backends.console.EmailBackend"
# Sin EMAIL_BACKEND explícito: usa SMTP cuando hay servidor configurado.
EMAIL_BACKEND = os.environ.get(
    "EMAIL_BACKEND", _BACKEND_SMTP if EMAIL_HOST else _BACKEND_CONSOLA
)
DEFAULT_FROM_EMAIL = os.environ.get(
    "EMAIL_FROM", EMAIL_HOST_USER or "BirdWatch <no-reply@birdwatch.local>"
)
CODIGO_RECUPERACION_MINUTOS = int(os.environ.get("CODIGO_RECUPERACION_MINUTOS", "15"))

# ------------------------------------------------------------------ Identidad del sitio
FRASE_INSPIRADORA = "Cada ave cuenta, cada observación importa"
# El convenio con la red de observadores aún no existe: la sección se gestiona
# desde el panel de contenido y permanece desactivada por defecto.
ALIADO = ""
NOMBRE_PARQUE = "Parque Ecológico San Antonio del Tequendama"

# Enlaces directos a las redes del proyecto. Cambia las URL aqui en un solo lugar.
REDES_SOCIALES = [
    {"nombre": "Facebook", "icono": "f", "url": "https://www.facebook.com/"},
    {"nombre": "Instagram", "icono": "◎", "url": "https://www.instagram.com/"},
    {"nombre": "YouTube", "icono": "▶", "url": "https://www.youtube.com/"},
]

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
