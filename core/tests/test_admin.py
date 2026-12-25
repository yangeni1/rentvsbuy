from django.contrib import admin
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from core.models import Calculation, Mortgage, Property, RentScenario

from .factories import create_calculation


class AdminRegistrationTests(TestCase):
    def test_all_models_are_registered(self):
        for model in (Property, Mortgage, RentScenario, Calculation):
            self.assertTrue(admin.site.is_registered(model))

    def test_admin_classes_have_display_and_search(self):
        for model in (Property, Mortgage, RentScenario, Calculation):
            model_admin = admin.site._registry[model]
            self.assertTrue(model_admin.list_display)
            self.assertTrue(model_admin.search_fields)

    def test_admin_changelists_load_and_search(self):
        create_calculation()
        user = get_user_model().objects.create_superuser(
            username='admin',
            email='admin@example.com',
            password='strong-test-password',
        )
        self.client.force_login(user)

        for model_name in ('property', 'mortgage', 'rentscenario', 'calculation'):
            url = reverse(f'admin:core_{model_name}_changelist')
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200, model_name)
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200)
            search_response = self.client.get(url, {'q': 'Казань'})
            self.assertEqual(search_response.status_code, 200, model_name)

    def test_admin_change_page_for_calculation(self):
        calculation = create_calculation()
        user = get_user_model().objects.create_superuser(
            username='admin2',
            email='admin2@example.com',
            password='strong-test-password',
        )
        self.client.force_login(user)
        url = reverse('admin:core_calculation_change', args=[calculation.pk])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Покупать')
