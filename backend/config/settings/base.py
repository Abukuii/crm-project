"""Umumiy sozlamalar. Muhitga xos qiymatlar dev.py / prod.py / test.py da."""

from datetime import timedelta
from pathlib import Path

import environ
from celery.schedules import crontab

BASE_DIR = Path(__file__).resolve().parents[2]

env = environ.Env()
if (BASE_DIR / ".env").exists():
    environ.Env.read_env(BASE_DIR / ".env")

SECRET_KEY = env("DJANGO_SECRET_KEY", default="")
DEBUG = env.bool("DJANGO_DEBUG", default=False)
ALLOWED_HOSTS = env.list("DJANGO_ALLOWED_HOSTS", default=["localhost", "127.0.0.1"])
CSRF_TRUSTED_ORIGINS = env.list("DJANGO_CSRF_TRUSTED_ORIGINS", default=[])

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # 3rd party
    "rest_framework",
    "rest_framework_simplejwt.token_blacklist",
    "django_filters",
    "drf_spectacular",
    "corsheaders",
    "django_celery_beat",
    # loyiha modullari (bog'liqlik tartibida)
    "apps.core",
    "apps.tenancy",
    "apps.accounts",
    "apps.catalog",
    "apps.currency",
    "apps.inventory",
    "apps.purchasing",
    "apps.sales",
    "apps.finance",
    "apps.reminders",
    "apps.notifications",
    "apps.reports",
    "apps.dataio",
    "apps.saas",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

DATABASES = {
    "default": env.db("DATABASE_URL", default="postgres://crm:crm@localhost:5432/crm"),
}
DATABASES["default"]["CONN_MAX_AGE"] = env.int("DB_CONN_MAX_AGE", default=60)
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

AUTH_USER_MODEL = "accounts.User"
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
]
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 8},
    },
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "uz"
LANGUAGES = [("uz", "O'zbekcha"), ("ru", "Русский"), ("en", "English")]
TIME_ZONE = "Asia/Tashkent"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}

# ── REST API ────────────────────────────────────────────────────────────────
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_FILTER_BACKENDS": [
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.OrderingFilter",
    ],
    "DEFAULT_PAGINATION_CLASS": "apps.core.pagination.DefaultPagination",
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "EXCEPTION_HANDLER": "apps.core.exceptions.api_exception_handler",
    "DEFAULT_THROTTLE_RATES": {
        "login": env("THROTTLE_LOGIN", default="5/min"),
        "pin": env("THROTTLE_PIN", default="10/min"),
        "signup": env("THROTTLE_SIGNUP", default="20/hour"),
        "code": env("THROTTLE_CODE", default="10/min"),
    },
    "COERCE_DECIMAL_TO_STRING": True,
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=env.int("JWT_ACCESS_MINUTES", default=15)),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=env.int("JWT_REFRESH_DAYS", default=30)),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "UPDATE_LAST_LOGIN": True,
    "AUTH_HEADER_TYPES": ("Bearer",),
}
# Refresh token httpOnly cookie'da saqlanadi (XSS orqali o'g'irlab bo'lmaydi)
# Rotatsiyadan keyin eski refresh token shuncha soniya ishlaydi (bir nechta vkladka / uzilgan javob)
JWT_ROTATION_GRACE_SECONDS = env.int("JWT_ROTATION_GRACE_SECONDS", default=60)
JWT_REFRESH_COOKIE = {
    "name": "crm_refresh",
    "path": "/api/v1/auth/",
    "secure": env.bool("JWT_COOKIE_SECURE", default=True),
    "samesite": "Lax",
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Savdo API",
    "VERSION": "2.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "SERVE_PERMISSIONS": ["rest_framework.permissions.IsAuthenticated"],
    "COMPONENT_SPLIT_REQUEST": True,
    "ENUM_NAME_OVERRIDES": {
        "CurrencyEnum": "apps.core.money.CURRENCY_CHOICES",
        "SalePaymentMethodEnum": "apps.sales.models.SalePayment.METHOD_CHOICES",
        "DebtPaymentMethodEnum": "apps.sales.models.CustomerPayment.METHOD_CHOICES",
    },
}

CORS_ALLOWED_ORIGINS = env.list("CORS_ALLOWED_ORIGINS", default=[])
CORS_ALLOW_CREDENTIALS = True

# ── Celery ──────────────────────────────────────────────────────────────────
CELERY_BROKER_URL = env("REDIS_URL", default="redis://localhost:6379/0")
CELERY_RESULT_BACKEND = None
CELERY_TIMEZONE = TIME_ZONE
CELERY_TASK_ACKS_LATE = True
CELERY_WORKER_PREFETCH_MULTIPLIER = 1
CELERY_BEAT_SCHEDULER = "django_celery_beat.schedulers:DatabaseScheduler"
CELERY_BEAT_SCHEDULE = {
    "fetch-cbu-rates": {
        "task": "apps.currency.tasks.fetch_cbu_rates_task",
        "schedule": crontab(hour="9,12,18", minute=5),
    },
    "saas-subscription-reminders": {
        "task": "apps.saas.tasks.send_subscription_reminders",
        "schedule": crontab(hour=10, minute=0),
    },
}

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": env("REDIS_URL", default="redis://localhost:6379/0"),
    }
}

# ── Tashqi xizmatlar ────────────────────────────────────────────────────────
CBU_RATES_URL = env("CBU_RATES_URL", default="https://cbu.uz/uz/arkhiv-kursov-valyut/json/")
CBU_CURRENCIES = env.list("CBU_CURRENCIES", default=["USD", "EUR", "RUB"])
TELEGRAM_BOT_TOKEN = env("TELEGRAM_BOT_TOKEN", default="")
# Ro'yxatdan o'tish boti: @ belgisisiz nomi va webhook maxfiy kaliti
TELEGRAM_BOT_USERNAME = env("TELEGRAM_BOT_USERNAME", default="")
TELEGRAM_WEBHOOK_SECRET = env("TELEGRAM_WEBHOOK_SECRET", default="")
APP_DOMAIN = env("APP_DOMAIN", default="savdolarim.uz")
# Django admin manzili (savdolarim.uz/admin — platforma egasi paneli, SPA)
DJANGO_ADMIN_PATH = env("DJANGO_ADMIN_PATH", default="django-admin").strip("/")

# ── Ommaviy platforma (SaaS) ────────────────────────────────────────────────
SAAS_TRIAL_DAYS = env.int("SAAS_TRIAL_DAYS", default=30)
SAAS_MONTHLY_PRICE = env.int("SAAS_MONTHLY_PRICE", default=300000)
# Yangi akkaunt ochilganda xabar boradigan chat (platforma egasining Telegram ID'si)
SAAS_ADMIN_TELEGRAM_CHAT_ID = env("SAAS_ADMIN_TELEGRAM_CHAT_ID", default="")
SAAS_CONTACT_NAME = env("SAAS_CONTACT_NAME", default="Nematov Otabek")
SAAS_CONTACT_TELEGRAM = env("SAAS_CONTACT_TELEGRAM", default="@jasurovich_O")
SAAS_CONTACT_PHONE = env("SAAS_CONTACT_PHONE", default="+998 99 031 30 60")
SAAS_CONTACT_EMAIL = env("SAAS_CONTACT_EMAIL", default="")

# AI tahlil (OpenAI-mos API; standart — Groq). Kalit bo'sh bo'lsa AI o'chiq.
AI_API_KEY = env("AI_API_KEY", default="")
AI_BASE_URL = env("AI_BASE_URL", default="https://api.groq.com/openai/v1")
AI_MODEL = env("AI_MODEL", default="llama-3.3-70b-versatile")
AI_DAILY_LIMIT = env.int("AI_DAILY_LIMIT", default=5)

# Email (tasdiqlash kodlari). EMAIL_HOST bo'sh bo'lsa email ulash o'chiq.
# Gmail uchun: EMAIL_HOST=smtp.gmail.com, EMAIL_PORT=587, EMAIL_USE_TLS=True, ilova paroli.
EMAIL_HOST = env("EMAIL_HOST", default="")
EMAIL_PORT = env.int("EMAIL_PORT", default=587)
EMAIL_HOST_USER = env("EMAIL_HOST_USER", default="")
EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD", default="")
EMAIL_USE_TLS = env.bool("EMAIL_USE_TLS", default=True)
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", default="Savdolarim <noreply@savdolarim.uz>")
# Push bildirishnomalari (VAPID). Bo'sh bo'lsa — push o'chiq.
# Kalit yaratish: python manage.py generate_vapid_keys --env
VAPID_PUBLIC_KEY = env("VAPID_PUBLIC_KEY", default="")
VAPID_PRIVATE_KEY = env("VAPID_PRIVATE_KEY", default="")
VAPID_SUBJECT = env("VAPID_SUBJECT", default="mailto:admin@savdolarim.uz")
# Excel import cheklovlari
IMPORT_MAX_ROWS = env.int("IMPORT_MAX_ROWS", default=5000)
IMPORT_MAX_BYTES = env.int("IMPORT_MAX_BYTES", default=5 * 1024 * 1024)

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "plain": {"format": "%(asctime)s %(levelname)s %(name)s %(message)s"},
    },
    "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "plain"}},
    "root": {"handlers": ["console"], "level": env("LOG_LEVEL", default="INFO")},
}
