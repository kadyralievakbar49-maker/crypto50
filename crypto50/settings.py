"""Минимальные настройки Django для прототипа Crypto50 (без БД)."""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = "prototype-not-secret-change-me"
DEBUG = True
ALLOWED_HOSTS = ["*"]

INSTALLED_APPS = [
    "django.contrib.staticfiles",
]

MIDDLEWARE = [
    "django.middleware.common.CommonMiddleware",
]

ROOT_URLCONF = "crypto50.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {"context_processors": []},
    }
]

WSGI_APPLICATION = "crypto50.wsgi.application"
ASGI_APPLICATION = "crypto50.asgi.application"

# База данных не используется — данные лежат в data/coins.json.
DATABASES = {}

USE_TZ = True
TIME_ZONE = "UTC"
LANGUAGE_CODE = "ru-ru"
USE_I18N = False

STATIC_URL = "static/"

# Путь к собранному JSON с монетами.
COINS_JSON = BASE_DIR / "data" / "coins.json"
