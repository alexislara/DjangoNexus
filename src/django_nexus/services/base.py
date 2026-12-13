from abc import abstractmethod
from typing import Protocol

from django.contrib.auth.models import AbstractBaseUser
from django.db import transaction
from django.db.models import Model

from django_nexus.save.handled import SaveHandled


class ServiceBase[TModel: Model](Protocol):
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
        self.model_class = model
        self._save_handler =  SaveHandled[TModel]()

    @property
    def handler(self) -> SaveHandled:
        return self._save_handler

    @transaction.atomic
    def action_controller(self, validated_data):
        method = getattr(self, self.action)
        return method(validated_data)


class ServiceGenerics[TModel](Service[TModel]):
    def create(self, validated_data):
        self.handler.save(self.model_class, validated_data)
        return validated_data

    def update(self, validated_data):
        self.handler.save(
            self.model_class,
            validated_data,
            instance=self.instance,
        )
        return validated_data
