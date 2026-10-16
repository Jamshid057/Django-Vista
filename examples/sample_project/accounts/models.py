from django.db import models


class Timestamped(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class User(Timestamped):
    email = models.EmailField(unique=True)
    display_name = models.CharField(max_length=120)
    manager = models.ForeignKey('self', null=True, blank=True, on_delete=models.SET_NULL)


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    bio = models.TextField(blank=True)
