import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent.parent

load_dotenv(BASE_DIR / ".env")


def get_env_bool(name, default=False):
    value = os.environ.get(name)
    if value is None:
        return default
    return value.lower() in {"1", "true", "yes", "on"}


def get_env_list(name, default=""):
    value = os.environ.get(name, default)
    items = [item.strip() for item in value.split(",") if item.strip()]
    return items


SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "unsafe-secret-key")
DEBUG = get_env_bool("DJANGO_DEBUG", False)
ALLOWED_HOSTS = get_env_list("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1")

INSTALLED_APPS = [
    "unfold",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "apps.accounts.apps.AccountsConfig",
    "allauth",
    "allauth.account",
    "apps.core",
    "apps.notifications_center.apps.NotificationsCenterConfig",
    "apps.blog.apps.BlogConfig",
    "apps.ai_integration.apps.AiIntegrationConfig",
    "apps.catalog.apps.CatalogConfig",
    "apps.platform_settings.apps.PlatformSettingsConfig",
    "apps.products.apps.ProductsConfig",
    "apps.commerce.apps.CommerceConfig",
    "apps.after_sales.apps.AfterSalesConfig",
    "apps.messaging.apps.MessagingConfig",
    "notifications",
    "django_ckeditor_5",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "allauth.account.middleware.AccountMiddleware",
    "apps.core.middleware.RequestLoggingMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "pisces_business.urls"

TEMPLATES: list[dict[str, object]] = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "apps.core.context_processors.site_context",
            ],
        },
    }
]

WSGI_APPLICATION = "pisces_business.wsgi.application"

DB_ENGINE = os.environ.get("DB_ENGINE", "sqlite").lower()
DATABASES: dict[str, dict[str, Any]]
if DB_ENGINE == "mysql":
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.mysql",
            "NAME": os.environ.get("DB_NAME", "django_framework"),
            "USER": os.environ.get("DB_USER", "root"),
            "PASSWORD": os.environ.get("DB_PASSWORD", ""),
            "HOST": os.environ.get("DB_HOST", "127.0.0.1"),
            "PORT": os.environ.get("DB_PORT", "3306"),
            "OPTIONS": {
                "charset": "utf8mb4",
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

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"
    },
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "zh-hans"
TIME_ZONE = os.environ.get("DJANGO_TIME_ZONE", "Asia/Shanghai")
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
SERVE_STATIC_FILES = get_env_bool("DJANGO_SERVE_STATIC_FILES", False)
SERVE_MEDIA_FILES = get_env_bool("DJANGO_SERVE_MEDIA_FILES", False)
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

CKEDITOR_5_UPLOAD_PATH = "blog/ckeditor/"
CKEDITOR_5_CONFIGS: dict[str, dict] = {
    "default": {
        "toolbar": [
            "heading",
            "|",
            "bold",
            "italic",
            "link",
            "bulletedList",
            "numberedList",
            "blockQuote",
            "imageUpload",
            "undo",
            "redo",
        ],
        "image": {
            "toolbar": [
                "imageTextAlternative",
                "imageStyle:full",
                "imageStyle:side",
            ]
        },
        "language": "zh-cn",
        "height": 400,
    }
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

AUTH_USER_MODEL = "accounts.User"
AUTHENTICATION_BACKENDS = [
    "apps.accounts.backends.MultiIdentifierBackend",
    "allauth.account.auth_backends.AuthenticationBackend",
]

LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "home"
LOGOUT_REDIRECT_URL = "landing"

AUTH_REMEMBER_SECONDS = int(os.environ.get("AUTH_REMEMBER_SECONDS", "2592000"))
AUTH_RESET_GRANT_SECONDS = int(os.environ.get("AUTH_RESET_GRANT_SECONDS", "600"))
AUTH_CODE_MAX_ATTEMPTS = int(os.environ.get("AUTH_CODE_MAX_ATTEMPTS", "5"))
SESSION_COOKIE_AGE = AUTH_REMEMBER_SECONDS

ACCOUNT_ADAPTER = "apps.accounts.adapters.AccountAdapter"
ACCOUNT_FORMS = {"login": "apps.accounts.forms.AllauthLoginForm"}
ACCOUNT_LOGIN_METHODS = {"username", "email", "phone"}
ACCOUNT_SIGNUP_FIELDS = ["username*", "email*", "password1*", "password2*"]
ACCOUNT_EMAIL_VERIFICATION = "none"
ACCOUNT_UNIQUE_EMAIL = True
ACCOUNT_PREVENT_ENUMERATION = True
ACCOUNT_LOGOUT_ON_GET = False
ACCOUNT_SESSION_REMEMBER = None
ACCOUNT_USER_DISPLAY = "apps.accounts.adapters.user_display"
ACCOUNT_PASSWORD_RESET_BY_CODE_ENABLED = True
ACCOUNT_PASSWORD_RESET_BY_CODE_TIMEOUT = AUTH_RESET_GRANT_SECONDS
ACCOUNT_PASSWORD_RESET_BY_CODE_MAX_ATTEMPTS = AUTH_CODE_MAX_ATTEMPTS

DJANGO_NOTIFICATIONS_CONFIG = {
    "USE_JSONFIELD": True,
}

AUTH_STYLE = os.environ.get("AUTH_STYLE", "picture").lower()
if AUTH_STYLE == "vedio":
    AUTH_STYLE = "video"
AUTH_MEDIA = {
    "login": os.environ.get("AUTH_LOGIN_MEDIA", "accounts/brand/logo.png"),
    "register": os.environ.get("AUTH_REGISTER_MEDIA", "accounts/brand/logo.png"),
    "password_reset": os.environ.get(
        "AUTH_PASSWORD_RESET_MEDIA", "accounts/brand/logo.png"
    ),
}
AUTH_CODE_TTL = int(os.environ.get("AUTH_CODE_TTL", "300"))
AUTH_CODE_COOLDOWN = int(os.environ.get("AUTH_CODE_COOLDOWN", "60"))
USE_THIRD_PARTY_SERVICES = get_env_bool(
    "USE_THIRD_PARTY_SERVICES", get_env_bool("USE_THREE_SERIVCE", False)
)
AUTH_FIXED_SMS_CODE = os.environ.get("AUTH_FIXED_SMS_CODE", "246810")
AUTH_FIXED_EMAIL_CODE = os.environ.get("AUTH_FIXED_EMAIL_CODE", "135790")
IDENTITY_ENCRYPTION_KEY = os.environ.get("IDENTITY_ENCRYPTION_KEY", "")
PAYMENT_PROVIDER = os.environ.get("PAYMENT_PROVIDER", "mock")
MOCK_PAYMENT_CALLBACK_TOKEN = os.environ.get(
    "MOCK_PAYMENT_CALLBACK_TOKEN", "development-mock-payment"
)
AUTH_VERIFICATION_REDIS_URL = os.environ.get(
    "AUTH_VERIFICATION_REDIS_URL", "redis://localhost:6379/2"
)
CACHES = {
    "default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"},
    # Environment-specific settings opt in to Redis. The shared default must
    # never make local development depend on an external cache.
    "verification": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"},
}

ALIYUN_ACCESS_KEY_ID = os.environ.get("ALIYUN_ACCESS_KEY_ID", "")
ALIYUN_ACCESS_KEY_SECRET = os.environ.get("ALIYUN_ACCESS_KEY_SECRET", "")
ALIYUN_REQUEST_TIMEOUT = int(os.environ.get("ALIYUN_REQUEST_TIMEOUT", "10"))
ALIYUN_SMS_ENDPOINT = os.environ.get(
    "ALIYUN_SMS_ENDPOINT", "https://dysmsapi.aliyuncs.com/"
)
ALIYUN_SMS_SIGN_NAME = os.environ.get("ALIYUN_SMS_SIGN_NAME", "")
ALIYUN_SMS_TEMPLATE_CODE = os.environ.get("ALIYUN_SMS_TEMPLATE_CODE", "")
ALIYUN_EMAIL_ENDPOINT = os.environ.get(
    "ALIYUN_EMAIL_ENDPOINT", "https://dm.aliyuncs.com/"
)
ALIYUN_EMAIL_ACCOUNT_NAME = os.environ.get("ALIYUN_EMAIL_ACCOUNT_NAME", "")

EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

# AI 集成配置
AI_ENABLE_REAL_CALLS = get_env_bool("AI_ENABLE_REAL_CALLS", False)
AI_DEFAULT_PROVIDER = os.environ.get("AI_DEFAULT_PROVIDER", "volcano_ark")
AI_VOLCANO_API_KEY = os.environ.get("AI_VOLCANO_API_KEY", "")
AI_VOLCANO_BASE_URL = os.environ.get(
    "AI_VOLCANO_BASE_URL", "https://ark.cn-beijing.volces.com/api/v3"
)
AI_VOLCANO_DEFAULT_MODEL = os.environ.get(
    "AI_VOLCANO_DEFAULT_MODEL", "doubao-seedance-1-5-pro-251215"
)
# 仅用于向第三方公开参考图片；生成结果通过默认文件存储保存，与此配置无关。
AI_MEDIA_BASE_URL = os.environ.get("AI_MEDIA_BASE_URL", "").rstrip("/")
AI_TASK_POLL_INTERVAL_SECONDS = int(
    os.environ.get("AI_TASK_POLL_INTERVAL_SECONDS", "3")
)
AI_TASK_MAX_POLL_SECONDS = int(os.environ.get("AI_TASK_MAX_POLL_SECONDS", "600"))
AI_TASK_RESULT_STORAGE = os.environ.get("AI_TASK_RESULT_STORAGE", "ai_results/")

CELERY_BROKER_URL = os.environ.get("CELERY_BROKER_URL", "redis://localhost:6379/0")
CELERY_RESULT_BACKEND = os.environ.get(
    "CELERY_RESULT_BACKEND", "redis://localhost:6379/1"
)
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_TIMEZONE = TIME_ZONE
CELERY_WORKER_HIJACK_ROOT_LOGGER = False

LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO").upper()
DJANGO_AUTORELOAD_LOG_LEVEL = os.environ.get(
    "DJANGO_AUTORELOAD_LOG_LEVEL", "INFO"
).upper()
LOG_COLORIZE = get_env_bool("LOG_COLORIZE", False)
LOG_FILE_ENABLED = get_env_bool("LOG_FILE_ENABLED", False)
LOG_FILE_PATH = Path(os.environ.get("LOG_FILE_PATH", BASE_DIR / "logs/app.log"))
if not LOG_FILE_PATH.is_absolute():
    LOG_FILE_PATH = BASE_DIR / LOG_FILE_PATH
LOG_ASYNC_FILE_PATH = Path(
    os.environ.get("LOG_ASYNC_FILE_PATH", BASE_DIR / "logs/async.log")
)
if not LOG_ASYNC_FILE_PATH.is_absolute():
    LOG_ASYNC_FILE_PATH = BASE_DIR / LOG_ASYNC_FILE_PATH
LOG_ERROR_FILE_PATH = Path(
    os.environ.get("LOG_ERROR_FILE_PATH", BASE_DIR / "logs/error.log")
)
if not LOG_ERROR_FILE_PATH.is_absolute():
    LOG_ERROR_FILE_PATH = BASE_DIR / LOG_ERROR_FILE_PATH
LOG_ROTATION = os.environ.get("LOG_ROTATION", "100 MB")
LOG_RETENTION = os.environ.get("LOG_RETENTION", "14 days")
LOG_COMPRESSION = os.environ.get("LOG_COMPRESSION", "gz")
LOG_BACKTRACE = get_env_bool("LOG_BACKTRACE", False)
LOG_DIAGNOSE = get_env_bool("LOG_DIAGNOSE", False)

LOGGING: dict[str, Any] = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {
        "loguru": {
            "class": "pisces_business.logging.InterceptHandler",
        }
    },
    "root": {
        "handlers": ["loguru"],
        "level": LOG_LEVEL,
    },
    "loggers": {
        "django": {
            "handlers": ["loguru"],
            "level": LOG_LEVEL,
            "propagate": False,
        },
        "django.server": {
            "handlers": ["loguru"],
            "level": LOG_LEVEL,
            "propagate": False,
        },
        "django.utils.autoreload": {
            "handlers": ["loguru"],
            "level": DJANGO_AUTORELOAD_LOG_LEVEL,
            "propagate": False,
        },
        "gunicorn.error": {
            "handlers": ["loguru"],
            "level": LOG_LEVEL,
            "propagate": False,
        },
        "gunicorn.access": {
            "handlers": ["loguru"],
            "level": LOG_LEVEL,
            "propagate": False,
        },
    },
}

from .admin import *
