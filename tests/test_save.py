import pytest
from testapp.models import Item, Tag

from django_nexus.save import BulkSave, Save, SaveHandled
from django_nexus.save.handled import SingletonMeta

pytestmark = pytest.mark.usefixtures("db")


@pytest.fixture
def tags():
    return [Tag.objects.create(name="a"), Tag.objects.create(name="b")]


# --- Save ---------------------------------------------------------------


def test_get_many_to_many_fields_pops_relations_from_validated_data(tags):
    data = {"name": "x", "tags": tags}

    m2m = Save().get_many_to_many_fields(data, Item)

    assert m2m == {"tags": tags}
    assert data == {"name": "x"}


def test_get_many_to_many_fields_ignores_absent_relations():
    data = {"name": "x"}

    assert Save().get_many_to_many_fields(data, Item) == {}
    assert data == {"name": "x"}


def test_create_writes_model_and_sets_many_to_many(tags):
    instance = Save()._create(Item, {"name": "x", "price": 3, "tags": tags})

    assert instance.pk is not None
    assert Item.objects.get(pk=instance.pk).price == 3
    assert set(instance.tags.all()) == set(tags)


def test_create_with_invalid_field_raises_descriptive_type_error():
    with pytest.raises(
        TypeError, match=r"Got a `TypeError` when calling `Item\.objects\.create\(\)`"
    ):
        Save()._create(Item, {"name": "x", "unknown": 1})


def test_update_sets_attributes_and_many_to_many(tags):
    item = Item.objects.create(name="old", price=1)
    item.tags.set([tags[0]])

    result = Save()._update(item, {"name": "new", "tags": [tags[1]]})

    assert result is item
    item.refresh_from_db()
    assert item.name == "new"
    assert item.price == 1
    assert list(item.tags.all()) == [tags[1]]


def test_save_many_to_many_without_relations_returns_model():
    item = Item.objects.create(name="x")

    assert Save().save_many_to_many(item, {}) is item


# --- BulkSave -----------------------------------------------------------


def test_bulk_create_creates_all_objects():
    created = BulkSave()._bulk_create([{"name": "a"}, {"name": "b"}], Item)

    assert len(created) == 2
    assert sorted(Item.objects.values_list("name", flat=True)) == ["a", "b"]


def test_bulk_update_accepts_single_instance():
    item = Item.objects.create(name="a", price=1)
    item.price = 10

    assert BulkSave()._bulk_update(item, ["price"]) == 1
    item.refresh_from_db()
    assert item.price == 10


def test_bulk_update_accepts_list_of_instances():
    items = [Item.objects.create(name=n) for n in "ab"]
    for item in items:
        item.price = 5

    assert BulkSave()._bulk_update(items, ["price"]) == 2
    assert set(Item.objects.values_list("price", flat=True)) == {5}


@pytest.mark.parametrize(
    ("instances", "fields"),
    [([], ["price"]), ("item", [])],
)
def test_bulk_update_returns_zero_without_instances_or_fields(instances, fields):
    if instances == "item":
        instances = Item.objects.create(name="a")

    assert BulkSave()._bulk_update(instances, fields) == 0


# --- SaveHandled --------------------------------------------------------


def test_save_handled_is_singleton():
    assert SaveHandled() is SaveHandled()


def test_singleton_meta_keeps_one_instance_per_class():
    class A(metaclass=SingletonMeta):
        pass

    class B(metaclass=SingletonMeta):
        pass

    assert A() is A()
    assert A() is not B()


def test_save_without_instance_creates():
    instance = SaveHandled().save(Item, {"name": "new"})

    assert Item.objects.filter(pk=instance.pk, name="new").exists()


def test_save_with_instance_updates():
    item = Item.objects.create(name="old")

    result = SaveHandled().save(Item, {"name": "new"}, instance=item)

    assert result.pk == item.pk
    assert Item.objects.get().name == "new"


def test_bulk_handled_creates_with_model_class_and_data():
    created = SaveHandled().bulk_handled(Item, [], validated_data=[{"name": "a"}, {"name": "b"}])

    assert len(created) == 2
    assert Item.objects.count() == 2


def test_bulk_handled_updates_single_instance():
    item = Item.objects.create(name="a")
    item.price = 7

    assert SaveHandled().bulk_handled(item, ["price"]) == 1
    item.refresh_from_db()
    assert item.price == 7


def test_bulk_handled_update_rejects_list_of_instances():
    items = [Item.objects.create(name="a")]

    with pytest.raises(AssertionError):
        SaveHandled().bulk_handled(items, ["price"])


def test_bulk_handled_with_empty_data_falls_through_to_update_branch():
    with pytest.raises(AssertionError):
        SaveHandled().bulk_handled(Item, [], validated_data=[])
