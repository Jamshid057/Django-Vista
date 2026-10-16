from django.db import models as db
from django.db.models import Model as DjangoModel


class Category(DjangoModel):
    name = db.CharField(max_length=80, unique=True)
    parent = db.ForeignKey('self', null=True, on_delete=db.SET_NULL)


class Product(DjangoModel):
    sku = db.CharField(max_length=30, primary_key=True)
    title = db.CharField(max_length=200)
    price = db.DecimalField(max_digits=10, decimal_places=2)
    categories = db.ManyToManyField(Category, related_name='products')


class FeaturedProduct(Product):
    class Meta:
        proxy = True
