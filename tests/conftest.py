# tests/conftest.py
import django
from django.conf import settings


def pytest_configure():
    if not settings.configured:
        settings.configure(
            SECRET_KEY="test-secret-djangonexus",
            INSTALLED_APPS=[
                "django.contrib.contenttypes",
                "django.contrib.auth",
                "rest_framework",
                "django_filters",
            ],
            REST_FRAMEWORK={},
            USE_TZ=True,
        )
        django.setup()
