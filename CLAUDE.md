# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

`django_nexus` is a reusable library (published to PyPI as `django-nexus`) that layers on top of Django REST Framework to remove repetitive CRUD wiring. It is a library only: there is no Django project, `manage.py` or settings module in the repo. Tests configure Django in memory in `tests/conftest.py`.

The code is at `src/django_nexus/...`, imported as `django_nexus.<subpackage>`. The README is in Spanish and contains a quickstart (model, serializer, service, viewset, URLs). Ruff formats the Python code blocks in the README too.

Supported versions: Python ≥3.12, Django ≥4.2, DRF ≥3.15. DRF 3.18+ requires Django ≥5.2, so Django 4.2 resolves to DRF 3.17.

## Commands

Dependencies are managed with `uv` (Python ≥3.12, build backend hatchling).

```bash
uv sync --dev                              # install deps (CI uses --locked)
uv run pytest                              # run all tests
uv run pytest tests/test_nexus.py::test_x  # run a single test
uv run ruff check .                        # lint
uv run ruff format .                       # format (CI runs `ruff format --check --diff`)
uv build                                   # build sdist/wheel into dist/
```

CI (`.github/workflows/test.yml`) runs ruff check, ruff format check and pytest on every push and PR. Pytest runs as a matrix of Python 3.12/3.13 × Django 4.2/5.2. `uv.lock` pins the newest Django, so each job runs `uv sync --locked`, then `uv pip install "django~=X.Y.0"`, then `uv run --no-sync pytest`. To reproduce one combination locally, run the same steps.

## Release flow

- Do not bump `version` in `pyproject.toml` by hand. On each push to `main`, `version.yml` reads the commit messages since the last tag and works out the bump: `BREAKING CHANGE:` or `type!:` gives major, `feat:` gives minor, anything else gives patch. It then commits `chore(release): vX.Y.Z`, tags it and creates a GitHub release.
- Publishing a release triggers `python-publish.yml`, which builds with uv and publishes to PyPI through trusted publishing.
- Write commit messages in Conventional Commits style, because they decide the version bump.
- Work happens on `development`; PRs go to `main`.

## Architecture

The request flow is a chain of responsibility:

```
ViewSet (GenericViewsetService + mixins) → Service.action_controller → SaveHandled → Django model
```

- **`generic_viewset/`** (HTTP layer)
  - `GenericViewsetService` extends DRF `GenericViewSet` and `ValidatesAtributes`. Viewsets declare `queryset`, `serializer_class_default` (deliberately not DRF's `serializer_class`), an optional `serializer_class_object` dict that maps each action to a serializer, and `services_class`.
  - `dispatch()` calls `validations_execute()`, which runs every method whose name starts with `validate_` before DRF handles the request. Subclasses get validation by adding `validate_*` methods. These run before DRF's `initialize_request`, so `self.action` is not set yet and `self.request` is the raw Django request.
  - `mixins/`: `CreateServicesMixin` and `UpdateServicesMixin` validate the serializer, build the service as `get_service_class(user=, instance=, action=, model=)` and call `service.action_controller(serializer.validated_data)`. Update always passes `action="update"`, even for `partial_update`.
- **`services/`** (business layer)
  - `Service.action_controller` is `@transaction.atomic` and dispatches with `getattr(self, self.action)`. Every action name, including custom `@action`s, therefore needs a method of the same name on the service.
  - `ServiceGenerics` provides default `create` and `update` methods that call `self.handler.save(...)`.
  - Services return the `validated_data` dict, not the instance. The create response is serialized from that dict, so a POST response has no `id` unless the service writes it back into the dict.
- **`save/`** (persistence layer)
  - `Save._create` / `_update` pull many-to-many fields out of `validated_data`, write the model, then call `.set()` on each relation. `_update` receives the instance, even though the parameter is named `model`.
  - `BulkSave` wraps `bulk_create` and `bulk_update`.
  - `SaveHandled` combines `Save` and `BulkSave` and is a process-wide singleton (`SingletonMeta`). A single module-level instance is shared by every `Service`. Never keep per-request state on it; use local variables.
  - Quirks of `bulk_handled()`: `fields_update` is always required (pass `[]` for creates). The update path asserts a single `Model` instance, even though `_bulk_update` accepts lists. An empty `validated_data` falls through to the update branch.
- Method names such as `dispach` and `ValidatesAtributes` are misspelled but are part of the public API. Renaming them is a breaking change.

## Lint config notes

Ruff uses line length 100 with rules E, W, F, I, B, C4 and UP, and ignores E501. isort `known-first-party` is set to `config` and `apps`, which is left over from the host project. `django_nexus` is not in that list.
