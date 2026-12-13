from typing import Any

from django.db.models import Model

from django_nexus.save.base import Save
from django_nexus.save.bulk_save import BulkSave


class SingletonMeta(type):
    """Metaclase para implementar el patrón Singleton."""

    def __init__(
        self, name: str, bases: tuple[type, ...], dict: dict[str, Any], /, **kwds: Any
    ) -> None:
        self._instances = {}
        super().__init__(name, bases, dict, **kwds)

    def __call__(cls, *args, **kwargs):
        if cls not in cls._instances:
            instance = super().__call__(*args, **kwargs)
            cls._instances[cls] = instance
        return cls._instances[cls]


class SaveHandled(Save, BulkSave, metaclass=SingletonMeta):
    def dispatch[TModel](self, model: TModel, validated_data: dict, instance: TModel) -> TModel:
        if not instance:
            return self._create(model, validated_data)

        return self._update(instance, validated_data)

    def bulk_handled[TModel](
        self,
        instance: TModel | list[TModel],
        fields_update: list[str],
        validated_data: list[dict] | None = None,
        batch_size: int = 1000,
        ignore_conflicts: bool = False,
    ):
        if (
            validated_data
            and isinstance(instance, type)
            and issubclass(instance, Model)
        ):
            return self._bulk_create(
                validated_data,
                instance,
                batch_size,
                ignore_conflicts,
            )

        assert isinstance(instance, Model), (
            f"Assert in {self.__class__.__name__}"
            f"Error set model class instance {instance.__class__.__name__}"
        )

        return self._bulk_update(instance, fields_update, batch_size)

    def save[TModel](self, model: TModel, validated_data: dict, instance: TModel = None) -> TModel:
        return self.dispatch(model, validated_data, instance)
