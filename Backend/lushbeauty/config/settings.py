"""Configuración de Lush Beauty. Todo lo que cambia por entorno viene de variables
de entorno (ver `.env.example` en la raíz del repo); nada de infraestructura fija."""

import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent


def _bool(nombre: str, defecto: bool = False) -> bool:
    return os.environ.get(nombre, str(defecto)).strip().lower() in {"1", "true", "yes", "si"}


DEBUG = _bool("DJANGO_DEBUG", False)

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "")
if not SECRET_KEY:
    if not DEBUG:
        raise ImproperlyConfigured("Define DJANGO_SECRET_KEY (o DJANGO_DEBUG=true en desarrollo).")
    SECRET_KEY = "solo-desarrollo-no-usar-en-produccion"

# Ambiente: desarrollo | demo | piloto. Sin definir y sin depuración se asume el más restrictivo.
ENTORNO = os.environ.get("LUSH_ENTORNO", "").strip().lower() or ("desarrollo" if DEBUG else "piloto")

ALLOWED_HOSTS = [h for h in os.environ.get("DJANGO_ALLOWED_HOSTS", "").split(",") if h]
if DEBUG and not ALLOWED_HOSTS:
    ALLOWED_HOSTS = ["localhost", "127.0.0.1", "testserver"]

INSTALLED_APPS = [
    "django.contrib.contenttypes",
    "django.contrib.auth",
    "rest_framework",
    "apps.audit",
    "apps.identity",
    "apps.catalog",
    "apps.commissions",
    "apps.cashier",
    "apps.analytics",
    "apps.criteria_evaluation",
    "apps.decision_outcomes",
    "apps.decision_scenarios",
    "apps.financial_models",
    "apps.guard",
    "apps.imports",
    "apps.insight",
    "apps.recommendations",
    "apps.notifications",
    "apps.payroll",
    "apps.sales",
    "apps.demo",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.common.CommonMiddleware",
    "shared.middleware.LimpiarContextoSalonMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

# Las migraciones viven dentro de cada módulo (persistence/), no en la raíz de la app.
MIGRATION_MODULES = {
    "audit": "apps.audit.persistence.migrations",
    "identity": "apps.identity.persistence.migrations",
    "decision_scenarios": "apps.decision_scenarios.persistence.migrations",
    "imports": "apps.imports.persistence.migrations",
    "guard": "apps.guard.persistence.migrations",
    "catalog": "apps.catalog.persistence.migrations",
    "commissions": "apps.commissions.persistence.migrations",
    "cashier": "apps.cashier.persistence.migrations",
    "notifications": "apps.notifications.persistence.migrations",
    "payroll": "apps.payroll.persistence.migrations",
    "sales": "apps.sales.persistence.migrations",
}

# PostgreSQL es obligatorio: el aislamiento por salón se apoya en RLS.
# El usuario de la app NO debe ser superusuario (los superusuarios saltan RLS).
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ.get("POSTGRES_DB", "lushbeauty"),
        "USER": os.environ.get("POSTGRES_USER", "lushbeauty"),
        "PASSWORD": os.environ.get("POSTGRES_PASSWORD", ""),
        "HOST": os.environ.get("POSTGRES_HOST", "localhost"),
        "PORT": os.environ.get("POSTGRES_PORT", "5432"),
    }
}

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["apps.identity.api.authentication.TokenAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
}

# --- Servidor público (ver docs/despliegue.md) ---
# Detrás de un proxy propio que termina HTTPS (Caddy): confiar en sus cabeceras para el esquema y la IP del cliente.
CONFIAR_EN_PROXY = _bool("CONFIAR_EN_PROXY", False)
if CONFIAR_EN_PROXY:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
# Intentos de ingreso por dirección y por minuto. En desarrollo no limita, para no estorbar a las pruebas.
LOGIN_RATE = os.environ.get("LOGIN_RATE", "" if DEBUG else "10/min")
if not DEBUG:
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_REFERRER_POLICY = "same-origin"

# Descuento (fracción del precio de lista de la línea) que una especialista puede aplicar sin
# aprobación. Valor ilustrativo del diseño; pendiente de la decisión 8 con la administradora.
# --- Outbox / n8n: sin URL o secreto el publicador no corre; los eventos quedan pendientes ---
N8N_WEBHOOK_URL = os.environ.get("N8N_WEBHOOK_URL", "")
N8N_WEBHOOK_SECRET = os.environ.get("N8N_WEBHOOK_SECRET", "")
# Vigencia del enlace al comprobante que viaja en el aviso de liquidación (F13-T3).
ENLACE_COMPROBANTE_HORAS = int(os.environ.get("ENLACE_COMPROBANTE_HORAS", "72"))
OUTBOX_MAX_INTENTOS = int(os.environ.get("OUTBOX_MAX_INTENTOS", "5"))

VENTAS_UMBRAL_DESCUENTO_SIN_APROBACION = os.environ.get("VENTAS_UMBRAL_DESCUENTO", "0.10")

# Vigencia del token de sesión, en segundos.
AUTH_TOKEN_MAX_AGE = int(os.environ.get("AUTH_TOKEN_MAX_AGE", 8 * 3600))

LANGUAGE_CODE = "es"
TIME_ZONE = "America/La_Paz"
USE_I18N = True
USE_TZ = True

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
