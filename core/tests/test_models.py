from django.core.exceptions import ValidationError
from django.test import TestCase

from core.models import Calculation, Mortgage, Property, RentScenario

from .factories import create_calculation, create_stored_inputs, mortgage_data, property_data, scenario_data


class PropertyModelTests(TestCase):
    def test_str_and_absolute_url(self):
        property_obj = Property.objects.create(**property_data())
        self.assertEqual(str(property_obj), '2-комнатная у метро, Казань')
        self.assertEqual(property_obj.get_absolute_url(), '/')

    def test_price_below_minimum_fails_validation(self):
        property_obj = Property(**property_data(price=50_000))
        with self.assertRaises(ValidationError) as context:
            property_obj.full_clean()
        self.assertIn('price', context.exception.message_dict)

    def test_negative_area_fails_validation(self):
        property_obj = Property(**property_data(area=0))
        with self.assertRaises(ValidationError) as context:
            property_obj.full_clean()
        self.assertIn('area', context.exception.message_dict)


class MortgageModelTests(TestCase):
    def setUp(self):
        self.property = Property.objects.create(**property_data())

    def test_principal_and_monthly_payment(self):
        mortgage = Mortgage(property=self.property, **mortgage_data())
        self.assertEqual(mortgage.principal, 6_000_000)
        self.assertAlmostEqual(mortgage.monthly_payment(), 66_065.17, places=2)

    def test_str(self):
        mortgage = Mortgage(property=self.property, **mortgage_data())
        self.assertEqual(str(mortgage), 'Ипотека на 2-комнатная у метро')

    def test_down_payment_must_be_less_than_price(self):
        mortgage = Mortgage(
            property=self.property,
            **mortgage_data(down_payment=self.property.price),
        )
        with self.assertRaises(ValidationError) as context:
            mortgage.full_clean()
        self.assertIn('down_payment', context.exception.message_dict)

    def test_negative_down_payment_fails(self):
        mortgage = Mortgage(
            property=self.property,
            **mortgage_data(down_payment=-1),
        )
        with self.assertRaises(ValidationError) as context:
            mortgage.full_clean()
        self.assertIn('down_payment', context.exception.message_dict)

    def test_term_out_of_range_fails(self):
        mortgage = Mortgage(
            property=self.property,
            **mortgage_data(term_years=50),
        )
        with self.assertRaises(ValidationError) as context:
            mortgage.full_clean()
        self.assertIn('term_years', context.exception.message_dict)

    def test_valid_mortgage_passes_full_clean(self):
        mortgage = Mortgage(property=self.property, **mortgage_data())
        mortgage.full_clean()


class RentScenarioModelTests(TestCase):
    def setUp(self):
        self.property = Property.objects.create(**property_data())

    def test_valid_scenario_passes_full_clean(self):
        scenario = RentScenario(property=self.property, **scenario_data())
        scenario.full_clean()

    def test_income_must_exceed_expenses(self):
        scenario = RentScenario(
            property=self.property,
            **scenario_data(monthly_income=60_000, monthly_expenses=60_000),
        )
        with self.assertRaises(ValidationError) as context:
            scenario.full_clean()
        self.assertIn('monthly_income', context.exception.message_dict)

    def test_rent_must_fit_budget_after_expenses(self):
        scenario = RentScenario(
            property=self.property,
            **scenario_data(monthly_rent=200_000),
        )
        with self.assertRaises(ValidationError) as context:
            scenario.full_clean()
        self.assertIn('monthly_rent', context.exception.message_dict)

    def test_horizon_out_of_range_fails(self):
        scenario = RentScenario(
            property=self.property,
            **scenario_data(horizon_years=45),
        )
        with self.assertRaises(ValidationError) as context:
            scenario.full_clean()
        self.assertIn('horizon_years', context.exception.message_dict)

    def test_str_contains_city_and_rent(self):
        scenario = RentScenario(property=self.property, **scenario_data())
        self.assertIn('Казань', str(scenario))
        self.assertIn('45', str(scenario))


class CalculationModelTests(TestCase):
    def test_calculation_links_mortgage_and_scenario(self):
        calculation = create_calculation()
        self.assertEqual(calculation.property.title, '2-комнатная у метро')
        self.assertEqual(calculation.recommendation, 'Покупать')
        self.assertIn('Покупать', str(calculation))
        self.assertEqual(calculation.mortgage.calculations.count(), 1)
        self.assertEqual(calculation.rent_scenario.calculations.count(), 1)

    def test_delete_property_cascades(self):
        calculation = create_calculation()
        calculation.mortgage.property.delete()
        self.assertFalse(Calculation.objects.exists())
        self.assertFalse(Mortgage.objects.exists())
        self.assertFalse(RentScenario.objects.exists())

    def test_related_names_and_ordering(self):
        create_stored_inputs()
        self.assertEqual(Property.objects.first().mortgages.count(), 1)
        self.assertEqual(Property.objects.first().rent_scenarios.count(), 1)
