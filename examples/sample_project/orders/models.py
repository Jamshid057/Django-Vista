from django.db import models


class Order(models.Model):
    customer = models.ForeignKey('accounts.User', on_delete=models.PROTECT)
    placed_at = models.DateTimeField(auto_now_add=True)
    products = models.ManyToManyField('catalog.Product', through='OrderLine')


class OrderLine(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='lines')
    product = models.ForeignKey('catalog.Product', on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField(default=1)
