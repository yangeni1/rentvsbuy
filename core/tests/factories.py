from datetime import date

from core.models import Mortgage, Property, RentScenario
from core.services.calculator import RentVsBuyCalculator

DEFAULT_PROPERTY = {
    'title': '2-комнатная у метро',
    'city': 'Казань',
    'price': 8_000_000,
    'area': 54,
    'property_type': 'apartment',
    'expected_appreciation': 5,
    'cadastral_value': 6_500_000,
    'property_tax_rate': 0.1,
    'maintenance_rate': 1,
    'transaction_costs_rate': 2,
}

DEFAULT_MORTGAGE = {
    'down_payment': 2_000_000,
    'annual_rate': 12,
    'term_years': 20,
    'start_date': date(2026, 1, 1),
}

DEFAULT_SCENARIO = {
    'monthly_rent': 45_000,
    'rent_growth_rate': 7,
    'utilities_rented': 3_000,
    'utilities_owned': 5_000,
    'horizon_years': 15,
    'monthly_income': 200_000,
    'income_growth_rate': 5,
    'monthly_expenses': 60_000,
    'expenses_growth_rate': 4,
    'emergency_fund': 500_000,
    'investment_return': 8,
    'inflation': 4,
}


def property_data(**overrides):
    return {**DEFAULT_PROPERTY, **overrides}


def mortgage_data(**overrides):
    return {**DEFAULT_MORTGAGE, **overrides}


def scenario_data(**overrides):
    return {**DEFAULT_SCENARIO, **overrides}


def make_result(property_overrides=None, mortgage_overrides=None, scenario_overrides=None):
    property_obj = Property(**property_data(**(property_overrides or {})))
    mortgage = Mortgage(
        property=property_obj,
        **mortgage_data(**(mortgage_overrides or {})),
    )
    scenario = RentScenario(
        property=property_obj,
        **scenario_data(**(scenario_overrides or {})),
    )
    return RentVsBuyCalculator(property_obj, mortgage, scenario).calculate()


def create_stored_inputs(property_overrides=None, mortgage_overrides=None, scenario_overrides=None):
    property_obj = Property.objects.create(**property_data(**(property_overrides or {})))
    mortgage = Mortgage.objects.create(
        property=property_obj,
        **mortgage_data(**(mortgage_overrides or {})),
    )
    scenario = RentScenario.objects.create(
        property=property_obj,
        **scenario_data(**(scenario_overrides or {})),
    )
    return property_obj, mortgage, scenario


def create_calculation(**overrides):
    from core.models import Calculation

    property_obj, mortgage, scenario = create_stored_inputs(
        property_overrides=overrides.get('property_overrides'),
        mortgage_overrides=overrides.get('mortgage_overrides'),
        scenario_overrides=overrides.get('scenario_overrides'),
    )
    result = RentVsBuyCalculator(property_obj, mortgage, scenario).calculate()
    return Calculation.objects.create(
        mortgage=mortgage,
        rent_scenario=scenario,
        monthly_payment=result['monthly_payment'],
        affordability_ratio=result['affordability_ratio'],
        break_even_month=result['break_even_month'],
        buy_net_worth=result['buy_net_worth'],
        rent_net_worth=result['rent_net_worth'],
        difference=result['difference'],
        npv_difference=result['npv_difference'],
        recommendation=result['recommendation'],
        result_json=result,
    )
