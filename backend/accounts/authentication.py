"""
Accounts App — Local Bypass Authentication
==========================================
For personal local use: automatically authenticates all incoming requests
as a default local user, bypassing the login/registration requirements completely.
"""
from rest_framework.authentication import BaseAuthentication
from django.contrib.auth import get_user_model

class LocalBypassAuthentication(BaseAuthentication):
    def authenticate(self, request):
        User = get_user_model()
        user, _ = User.objects.get_or_create(
            username='localuser',
            email='localuser@local.com',
            is_active=True
        )
        # Return (user, auth_token)
        return (user, None)
