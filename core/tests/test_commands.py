from collections import Counter

from django.core.management import call_command
from django.test import TestCase

from core.models import Calculation, Mortgage, Property, RentScenario


class SeedDemoCommandTests(TestCase):
    def test_seed_creates_twelve_calculations(self):
        call_command('seed_demo', verbosity=0)
        self.assertEqual(Property.objects.count(), 12)
        self.assertEqual(Mortgage.objects.count(), 12)
        self.assertEqual(RentScenario.objects.count(), 12)
        self.assertEqual(Calculation.objects.count(), 12)

    def test_seed_is_idempotent_without_reset(self):
        call_command('seed_demo', verbosity=0)
        call_command('seed_demo', verbosity=0)
        self.assertEqual(Calculation.objects.count(), 12)

    def test_seed_reset_recreates_demo_data(self):
        call_command('seed_demo', verbosity=0)
        call_command('seed_demo', '--reset', verbosity=0)
        self.assertEqual(Calculation.objects.count(), 12)

    def test_seed_distribution_and_stored_results(self):
        call_command('seed_demo', verbosity=0)
        distribution = Counter(Calculation.objects.values_list('recommendation', flat=True))
        self.assertEqual(distribution['Покупать'], 8)
        self.assertEqual(distribution['Арендовать'], 3)
        self.assertEqual(distribution['Пока не по карману'], 1)

        for calculation in Calculation.objects.all():
            data = calculation.result_json
            for key in (
                'monthly_payment',
                'affordability_ratio',
                'break_even_month',
                'buy_net_worth',
                'rent_net_worth',
                'difference',
                'npv_difference',
                'real_difference',
                'recommendation',
                'series',
                'sensitivity',
                'sensitivity_summary',
                'inputs',
            ):
                self.assertIn(key, data)
            self.assertEqual(len(data['series']), data['inputs']['horizon_years'] * 12)
            self.assertGreater(len(data['sensitivity']), 0)
            self.assertEqual(calculation.recommendation, data['recommendation'])
