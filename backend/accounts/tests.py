from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status

User = get_user_model()

class AuthAPITestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.register_url = reverse('auth-register')
        self.login_url = reverse('auth-login')
        self.profile_url = reverse('auth-profile')
        self.user_data = {
            'username': 'nihalsingh',
            'email': 'nihalsinghwithroman@gmail.com',
            'password': 'strongpassword123',
            'password_confirm': 'strongpassword123'
        }

    def test_register_user_success(self):
        response = self.client.post(self.register_url, self.user_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(User.objects.count(), 1)
        self.assertEqual(User.objects.get().email, 'nihalsinghwithroman@gmail.com')

    def test_register_user_password_mismatch(self):
        bad_data = self.user_data.copy()
        bad_data['password_confirm'] = 'differentpassword'
        response = self.client.post(self.register_url, bad_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('password_confirm', response.data)

    def test_login_user_success(self):
        # Register user
        User.objects.create_user(
            username='nihalsingh',
            email='nihalsinghwithroman@gmail.com',
            password='strongpassword123'
        )
        
        # Login
        login_data = {
            'email': 'nihalsinghwithroman@gmail.com',
            'password': 'strongpassword123'
        }
        response = self.client.post(self.login_url, login_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)
        self.assertEqual(response.data['user']['username'], 'nihalsingh')

    def test_profile_requires_auth(self):
        response = self.client.get(self.profile_url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
