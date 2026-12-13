import pytest
from rest_framework import serializers
from rest_framework.test import APIRequestFactory
from testapp.models import Item, Tag

from django_nexus.generic_viewset import (
    CreateServicesMixin,
    GenericViewsetService,
    UpdateServicesMixin,
)
from django_nexus.generic_viewset.exceptions import SerializerIsNone, ServiceIsNone
from django_nexus.generic_viewset.mixins.base import BaseMixin
from django_nexus.services import ServiceGenerics

factory = APIRequestFactory()


class ItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = Item
        fields = ["id", "name", "price"]


class ItemNameSerializer(serializers.ModelSerializer):
    class Meta:
        model = Item
        fields = ["id", "name"]


class RecordingService(ServiceGenerics):
    """Records the constructor arguments of the last instance built."""

    calls: list = []

    def __init__(self, **kwargs):
        RecordingService.calls.append(kwargs)
        super().__init__(**kwargs)


class ItemViewSet(GenericViewsetService, CreateServicesMixin, UpdateServicesMixin):
    queryset = Item.objects.all()
    serializer_class_default = ItemSerializer
    services_class = RecordingService


@pytest.fixture(autouse=True)
def reset_calls():
    RecordingService.calls = []


# --- ValidatesAtributes -------------------------------------------------


def test_get_attribute_validate_lists_validate_methods():
    class Custom(ItemViewSet):
        def validate_extra(self):
            pass

    names = Custom().get_attribute_validate()

    assert set(names) == {
        "validate_queryset",
        "validate_serializer_class_default",
        "validate_service_class",
        "validate_extra",
    }


def test_validations_execute_runs_custom_validators():
    calls = []

    class Custom(ItemViewSet):
        def validate_extra(self):
            calls.append("extra")

    Custom().validations_execute()

    assert calls == ["extra"]


def test_validate_queryset_requires_queryset():
    class NoQueryset(ItemViewSet):
        queryset = None

    with pytest.raises(AssertionError, match="queryset"):
        NoQueryset().validations_execute()


def test_validate_serializer_class_default_requires_serializer():
    class NoSerializer(ItemViewSet):
        serializer_class_default = None

    with pytest.raises(AssertionError, match="serializer_class_default"):
        NoSerializer().validations_execute()


def test_validate_service_class_requires_service():
    class NoService(ItemViewSet):
        services_class = None

    with pytest.raises(ServiceIsNone, match="services_class"):
        NoService().validations_execute()


def test_exceptions_carry_default_message():
    assert "serializer_class is None" in str(SerializerIsNone())
    assert "service_controller_class is None" in str(ServiceIsNone())


# --- GenericViewsetService ----------------------------------------------


def test_get_serializer_class_falls_back_to_default():
    view = ItemViewSet()
    view.action = "create"

    assert view.get_serializer_class() is ItemSerializer


def test_get_serializer_class_uses_action_mapping():
    class Mapped(ItemViewSet):
        serializer_class_object = {"update": ItemNameSerializer}

    view = Mapped()
    view.action = "update"
    assert view.get_serializer_class() is ItemNameSerializer

    view.action = "create"
    assert view.get_serializer_class() is ItemSerializer


def test_get_serializer_class_without_any_serializer_fails():
    class NoSerializer(ItemViewSet):
        serializer_class_default = None

    view = NoSerializer()
    view.action = "create"

    with pytest.raises(AssertionError):
        view.get_serializer_class()


def test_get_service_class_builds_service_with_arguments():
    service = ItemViewSet().get_service_class(user=None, instance=None, action="create", model=Item)

    assert isinstance(service, RecordingService)
    assert service.model_class is Item


def test_get_service_class_without_service_fails():
    class NoService(ItemViewSet):
        services_class = None

    with pytest.raises(AssertionError):
        NoService().get_service_class()


def test_dispatch_runs_validations_before_handling_request():
    class NoService(ItemViewSet):
        services_class = None

    view = NoService.as_view({"post": "create"})

    with pytest.raises(ServiceIsNone):
        view(factory.post("/items/", {"name": "x"}, format="json"))


# --- BaseMixin ----------------------------------------------------------


def test_get_model_returns_queryset_model():
    assert ItemViewSet().get_model() is Item


def test_get_model_requires_queryset_instance():
    class NoQueryset(ItemViewSet):
        queryset = Item

    with pytest.raises(AssertionError):
        NoQueryset().get_model()


def test_base_mixin_init_sets_action_none():
    class Concrete(BaseMixin):
        def get_object(self):
            pass

        def get_service_class(self, *args, **kwargs):
            pass

        def get_serializer(self, *args, **kwargs):
            pass

    assert Concrete().action is None


# --- CreateServicesMixin / UpdateServicesMixin --------------------------


@pytest.mark.usefixtures("db")
def test_create_endpoint_persists_through_service():
    view = ItemViewSet.as_view({"post": "create"})

    response = view(factory.post("/items/", {"name": "x", "price": 4}, format="json"))

    assert response.status_code == 201
    assert response.data == {"name": "x", "price": 4}
    assert Item.objects.filter(name="x", price=4).exists()
    [call] = RecordingService.calls
    assert call["action"] == "create"
    assert call["instance"] is None
    assert call["model"] is Item


@pytest.mark.usefixtures("db")
def test_create_endpoint_returns_400_on_invalid_data():
    view = ItemViewSet.as_view({"post": "create"})

    response = view(factory.post("/items/", {"price": 4}, format="json"))

    assert response.status_code == 400
    assert "name" in response.data
    assert not Item.objects.exists()
    assert RecordingService.calls == []


def test_get_success_headers():
    view = ItemViewSet()

    assert view.get_success_headers({"url": "http://x/1/"}) == {"Location": "http://x/1/"}
    assert view.get_success_headers({"name": "x"}) == {}
    assert view.get_success_headers(None) == {}


@pytest.mark.usefixtures("db")
def test_update_endpoint_persists_through_service():
    item = Item.objects.create(name="old", price=1)
    view = ItemViewSet.as_view({"put": "update"})

    response = view(
        factory.put(f"/items/{item.pk}/", {"name": "new", "price": 9}, format="json"),
        pk=item.pk,
    )

    assert response.status_code == 200
    item.refresh_from_db()
    assert (item.name, item.price) == ("new", 9)
    [call] = RecordingService.calls
    assert call["action"] == "update"
    assert call["instance"].pk == item.pk


@pytest.mark.usefixtures("db")
def test_partial_update_uses_update_action():
    item = Item.objects.create(name="old", price=1)
    view = ItemViewSet.as_view({"patch": "partial_update"})

    response = view(factory.patch(f"/items/{item.pk}/", {"price": 5}, format="json"), pk=item.pk)

    assert response.status_code == 200
    item.refresh_from_db()
    assert (item.name, item.price) == ("old", 5)
    assert RecordingService.calls[0]["action"] == "update"


@pytest.mark.usefixtures("db")
def test_update_clears_prefetch_cache():
    item = Item.objects.create(name="x")
    item.tags.add(Tag.objects.create(name="t"))

    class Prefetched(ItemViewSet):
        queryset = Item.objects.prefetch_related("tags")

    captured = {}
    original_get_object = Prefetched.get_object

    def get_object(self):
        obj = original_get_object(self)
        assert obj._prefetched_objects_cache
        captured["obj"] = obj
        return obj

    Prefetched.get_object = get_object
    view = Prefetched.as_view({"patch": "partial_update"})

    response = view(factory.patch(f"/items/{item.pk}/", {"price": 2}, format="json"), pk=item.pk)

    assert response.status_code == 200
    assert captured["obj"]._prefetched_objects_cache == {}


@pytest.mark.parametrize("method", ["get_object", "get_service_class", "get_serializer"])
def test_base_service_mixin_abstract_methods_have_no_default_behaviour(method):
    from django_nexus.generic_viewset.mixins.base import BaseServiceMixin

    assert getattr(BaseServiceMixin, method)(None) is None
