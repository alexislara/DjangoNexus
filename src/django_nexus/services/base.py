from abc import abstractmethod
from typing import Protocol

from django.contrib.auth.models import AbstractBaseUser
from django.db import transaction
from django.db.models.base import Model

from django_nexus.save.handled import SaveHandled


class ServiceBase[TModel](Protocol):
    model_class: TModel
    instance: TModel

    @abstractmethod
    def create(self, validated_data: dict) -> dict:
        pass

    @abstractmethod
    def update(self, validated_data: dict) -> dict:
        pass


class Service[TModel](ServiceBase[TModel]):
    def __init__(
        self,
        user: AbstractBaseUser | None,
        instance: TModel,
        action: str,
        model: TModel,
    ) -> None:
        self.user = user
        self.action = action
        self.instance = instance
        self.model = model
        self._save_handler = SaveHandled()

    @property
    def handler(self) -> SaveHandled:
        return self._save_handler

    @transaction.atomic
    def action_controller(self, validated_data):
        method = getattr(self, self.action)
        return method(validated_data)


class ServiceGenerics[TModel: Model](Service[TModel]):
    def create(self, validated_data):
        self.handler.save(self.model, validated_data)
        return validated_data

    def update(self, validated_data):
        self.handler.save(self.model, validated_data, self.instance)
        return validated_data
