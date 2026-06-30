"""
Accounts App — Custom User Model
"""
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """
    Extended User model. We keep AbstractUser for compatibility
    with Django's built-in auth machinery (groups, permissions, etc.)
    and add our own fields here.
    """
    email = models.EmailField(unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']

    class Meta:
        db_table = 'auth_user'

    def __str__(self) -> str:
        return self.email
