from django.db import models


class Tag(models.Model):
    name = models.CharField(max_length=50)

    class Meta:
        app_label = "testapp"


class Item(models.Model):
    name = models.CharField(max_length=50)
    price = models.IntegerField(default=0)
    tags = models.ManyToManyField(Tag, blank=True)

    class Meta:
        app_label = "testapp"
