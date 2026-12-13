import django
import pytest
from django.conf import settings


def pytest_configure():
    if not settings.configured:
        settings.configure(
            SECRET_KEY="test-secret-djangonexus",
            DATABASES={"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}},
            INSTALLED_APPS=[
                "django.contrib.contenttypes",
                "django.contrib.auth",
                "rest_framework",
                "testapp",
            ],
            DEFAULT_AUTO_FIELD="django.db.models.AutoField",
            REST_FRAMEWORK={},
            USE_TZ=True,
        )
        django.setup()


@pytest.fixture(scope="session")
def django_db_setup():
    from django.core.management import call_command

    call_command("migrate", run_syncdb=True, verbosity=0)


@pytest.fixture
def db(django_db_setup):
    """Run each test inside a transaction that is rolled back at the end."""
    from django.db import transaction

    with transaction.atomic():
        yield
        transaction.set_rollback(True)
