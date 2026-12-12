from rest_framework import serializers


def test_abstraccion_instanciada_en_test():
    class BaseItemSerializer(serializers.Serializer):
        name = serializers.CharField(max_length=50)

    serializer = BaseItemSerializer(data={"name": "item-uno"})
    assert serializer.is_valid()
    assert serializer.validated_data == {"name": "item-uno"}
