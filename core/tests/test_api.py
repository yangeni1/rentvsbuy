from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from core.models import Calculation

from .factories import create_calculation


class CalculationApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_demo', verbosity=0)

    def test_list_returns_paginated_filtered_and_sorted_results(self):
        response = self.client.get(
            reverse('core:calculation_api_list'),
            {
                'city': 'Казань',
                'recommendation': 'Покупать',
                'sort': '-difference',
                'page_size': 1,
            },
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['count'], 2)
        self.assertEqual(data['page_size'], 1)
        self.assertEqual(data['pages'], 2)
        self.assertEqual(len(data['results']), 1)
        self.assertEqual(data['results'][0]['property']['city'], 'Казань')
        self.assertEqual(data['results'][0]['recommendation'], 'Покупать')

    def test_list_uses_safe_defaults_for_invalid_pagination_and_sort(self):
        response = self.client.get(
            reverse('core:calculation_api_list'),
            {'page': 'invalid', 'page_size': '1000', 'sort': 'unknown'},
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['page'], 1)
        self.assertEqual(data['page_size'], 50)
        self.assertEqual(data['results'][0]['id'], Calculation.objects.latest('created_at').id)

    def test_detail_returns_full_calculation_json(self):
        calculation = create_calculation()
        response = self.client.get(
            reverse('core:calculation_api_detail', args=[calculation.pk]),
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['id'], calculation.pk)
        self.assertEqual(data['property']['title'], calculation.property.title)
        self.assertEqual(data['mortgage']['term_years'], calculation.mortgage.term_years)
        self.assertEqual(data['result'], calculation.result_json)

    def test_detail_returns_404_for_unknown_calculation(self):
        response = self.client.get(reverse('core:calculation_api_detail', args=[999_999]))
        self.assertEqual(response.status_code, 404)
