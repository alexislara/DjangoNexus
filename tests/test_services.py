import pytest
from testapp.models import Item

from django_nexus.save import SaveHandled
from django_nexus.services import Service, ServiceGenerics

pytestmark = pytest.mark.usefixtures("db")


def make_service(cls, action, instance=None):
    return cls(user=None, instance=instance, action=action, model=Item)


def test_service_stores_constructor_arguments():
    item = Item(name="x")
    service = ServiceGenerics[Item](user=None, instance=item, action="update", model=Item)

    assert service.user == "u"
    assert service.instance is item
    assert service.action == "update"
    assert service.model_class is Item


def test_handler_is_shared_save_handled_singleton():
    a = make_service(ServiceGenerics, "create")
    b = make_service(ServiceGenerics, "create")

    assert isinstance(a.handler, SaveHandled)
    assert a.handler is b.handler is SaveHandled()


def test_generic_create_persists_and_returns_validated_data():
    data = {"name": "x", "price": 2}

    result = make_service(ServiceGenerics, "create").action_controller(data)

    assert result is data
    assert Item.objects.filter(name="x", price=2).exists()


def test_generic_update_persists_on_instance():
    item = Item.objects.create(name="old")

    result = make_service(ServiceGenerics, "update", instance=item).action_controller(
        {"name": "new"}
    )

    assert result == {"name": "new"}
    assert Item.objects.get(pk=item.pk).name == "new"


def test_action_controller_dispatches_custom_action():
    class CustomService(ServiceGenerics):
        def publish(self, validated_data):
            return {"published": validated_data["name"]}

    result = make_service(CustomService, "publish").action_controller({"name": "x"})

    assert result == {"published": "x"}


def test_action_controller_without_matching_method_raises():
    with pytest.raises(AttributeError):
        make_service(ServiceGenerics, "missing").action_controller({})


def test_action_controller_rolls_back_on_error():
    class FailingService(ServiceGenerics):
        def create(self, validated_data):
            super().create(validated_data)
            raise RuntimeError("boom")

    with pytest.raises(RuntimeError):
        make_service(FailingService, "create").action_controller({"name": "x"})

    assert not Item.objects.exists()


def test_service_subclass_must_implement_abstract_methods():
    class Incomplete(Service):
        def create(self, validated_data):
            return validated_data

    with pytest.raises(TypeError):
        make_service(Incomplete, "create")


@pytest.mark.parametrize("method", ["create", "update"])
def test_service_base_abstract_methods_have_no_default_behaviour(method):
    from django_nexus.services.base import ServiceBase

    assert getattr(ServiceBase, method)(None, {}) is None
