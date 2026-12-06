from django.test import TestCase
from django.urls import reverse

class SmokeTests(TestCase):
    def test_homepage_status_code(self):
        response = self.client.get(reverse('guest:home'))
        self.assertEqual(response.status_code, 200)

    def test_login_status_code(self):
        response = self.client.get(reverse('user:login'))
        self.assertEqual(response.status_code, 200)

    def test_register_status_code(self):
        response = self.client.get(reverse('user:register'))
        self.assertEqual(response.status_code, 200)

