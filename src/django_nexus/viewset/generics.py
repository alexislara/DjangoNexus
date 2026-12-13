from rest_framework.viewsets import GenericViewSet

from django_nexus.viewset.exceptions import ServiceIsNone


class ViewServicesGenerics(GenericViewSet):
    queryset = None
    services_class = None
    serializer_class_default = None
    serializer_class_object = {}


class GenericViewsetService(ViewServicesGenerics):
    def __init_subclass__(cls, **kargs) -> None:
        assert cls.queryset is not None, (
            f"'{cls.__name__}' should either include a `queryset` attribute, "
            "or override the `get_queryset()` method."
        )

        assert (
            cls.serializer_class_default is not None
        ), f"{cls.__name__}, Attribute expected serializer_class_default is None"

        assert cls.services_class is not None, ServiceIsNone(
            f"'{cls.__name__}' should either include a `services_class` attribute, "
            "or override the `get_services_class()` method."
        )
        super().__init_subclass__(**kargs)

    def get_service_class(self, *args, **kwargs):
        assert self.services_class is not None, (
            f"'{self.__class__.__name__}' should either include a `services_class` attribute, "
            "or override the `get_service_class()` method."
        )
        return self.services_class(*args, **kwargs)

    def get_serializer_class(self):
        serializer_class = self.serializer_class_object.get(
            self.action, self.serializer_class_default
        )
        assert serializer_class is not None, (
            f"'{self.__class__.__name__}' should either include a `serializer_class` attribute, "
            "or override the `get_serializer_class()` method."
        )

        return serializer_class
