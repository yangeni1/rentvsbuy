from django.test import TestCase

from core.forms import MortgageForm, PropertyForm, RentScenarioForm
from core.models import Property

from .factories import mortgage_data, property_data, scenario_data


class PropertyFormTests(TestCase):
    def test_valid_form(self):
        form = PropertyForm(data=property_data())
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data['city'], 'Казань')

    def test_price_too_low(self):
        form = PropertyForm(data=property_data(price=50_000))
        self.assertFalse(form.is_valid())
        self.assertIn('price', form.errors)

    def test_area_not_positive(self):
        form = PropertyForm(data=property_data(area=0))
        self.assertFalse(form.is_valid())
        self.assertIn('area', form.errors)

    def test_widgets_get_bootstrap_class(self):
        form = PropertyForm()
        self.assertIn('form-control', form.fields['title'].widget.attrs.get('class', ''))
        self.assertIn('form-select', form.fields['property_type'].widget.attrs.get('class', ''))


class MortgageFormTests(TestCase):
    def setUp(self):
        self.property = Property(**property_data())

    def test_valid_form(self):
        form = MortgageForm(data=mortgage_data(), property=self.property)
        self.assertTrue(form.is_valid(), form.errors)

    def test_down_payment_must_be_less_than_price(self):
        form = MortgageForm(
            data=mortgage_data(down_payment=self.property.price),
            property=self.property,
        )
        self.assertFalse(form.is_valid())
        self.assertIn('down_payment', form.errors)

    def test_negative_down_payment(self):
        form = MortgageForm(data=mortgage_data(down_payment=-100), property=self.property)
        self.assertFalse(form.is_valid())
        self.assertIn('down_payment', form.errors)

    def test_term_too_long(self):
        form = MortgageForm(data=mortgage_data(term_years=41), property=self.property)
        self.assertFalse(form.is_valid())
        self.assertIn('term_years', form.errors)

    def test_rate_out_of_range(self):
        form = MortgageForm(data=mortgage_data(annual_rate=101), property=self.property)
        self.assertFalse(form.is_valid())
        self.assertIn('annual_rate', form.errors)


class RentScenarioFormTests(TestCase):
    def test_valid_form(self):
        form = RentScenarioForm(data=scenario_data())
        self.assertTrue(form.is_valid(), form.errors)

    def test_income_must_exceed_expenses(self):
        form = RentScenarioForm(data=scenario_data(monthly_income=50_000, monthly_expenses=60_000))
        self.assertFalse(form.is_valid())
        self.assertIn('monthly_income', form.errors)

    def test_rent_must_fit_budget(self):
        form = RentScenarioForm(data=scenario_data(monthly_rent=150_000))
        self.assertFalse(form.is_valid())
        self.assertIn('monthly_rent', form.errors)

    def test_horizon_out_of_range(self):
        form = RentScenarioForm(data=scenario_data(horizon_years=41))
        self.assertFalse(form.is_valid())
        self.assertIn('horizon_years', form.errors)

    def test_empty_form_does_not_crash(self):
        form = RentScenarioForm(data={})
        self.assertFalse(form.is_valid())
