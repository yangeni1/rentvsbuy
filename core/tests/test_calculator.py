from django.test import SimpleTestCase

from .factories import make_result


class AnnuityTests(SimpleTestCase):
    def test_zero_rate_payment(self):
        from core.services.calculator import annuity_payment

        self.assertAlmostEqual(annuity_payment(1_200_000, 0, 1), 100_000, places=2)

    def test_known_payment(self):
        from core.services.calculator import annuity_payment

        payment = annuity_payment(1_000_000, 12, 1)
        self.assertAlmostEqual(payment, 88_848.79, places=2)

    def test_zero_principal_returns_zero(self):
        from core.services.calculator import annuity_payment

        self.assertEqual(annuity_payment(0, 12, 20), 0)

    def test_schedule_pays_off_principal(self):
        from core.services.calculator import build_schedule

        schedule = build_schedule(2_000_000, 12, 5)
        self.assertEqual(len(schedule), 60)
        self.assertEqual(schedule[-1]['balance'], 0)
        self.assertAlmostEqual(sum(row['principal'] for row in schedule), 2_000_000, places=2)
        self.assertAlmostEqual(schedule[0]['interest'], 20_000, places=2)

    def test_zero_rate_schedule_has_equal_principal_parts(self):
        from core.services.calculator import build_schedule

        schedule = build_schedule(120_000, 0, 1)
        self.assertEqual(len(schedule), 12)
        for row in schedule:
            self.assertAlmostEqual(row['principal'], 10_000, places=2)
            self.assertEqual(row['interest'], 0)
        self.assertEqual(schedule[-1]['balance'], 0)

    def test_max_loan_is_inverse_of_payment(self):
        from core.services.calculator import annuity_payment, max_loan_for_payment

        loan = max_loan_for_payment(50_000, 12, 20)
        self.assertAlmostEqual(annuity_payment(loan, 12, 20), 50_000, places=2)

    def test_monthly_rate_compounds_to_annual(self):
        from core.services.calculator import monthly_rate

        self.assertAlmostEqual((1 + monthly_rate(12)) ** 12, 1.12, places=9)


class CalculatorTests(SimpleTestCase):
    def test_base_scenario_recommends_buying(self):
        result = make_result()
        self.assertEqual(result['recommendation'], 'Покупать')
        self.assertEqual(result['affordability_status'], 'Комфортно')
        self.assertEqual(result['break_even_month'], 70)
        self.assertEqual(len(result['series']), 180)
        self.assertEqual(result['inputs']['horizon_years'], 15)
        self.assertGreater(result['difference'], 0)
        self.assertEqual(result['rent_advantage'], -result['difference'])

    def test_low_income_makes_purchase_unaffordable(self):
        result = make_result(scenario_overrides={'monthly_income': 80_000})
        self.assertEqual(result['recommendation'], 'Пока не по карману')
        self.assertEqual(result['affordability_status'], 'Рискованно')
        self.assertLess(result['available_cash'], 0)
        self.assertGreater(result['affordability_ratio'], 50)

    def test_income_changes_recommendation(self):
        base = make_result()
        low = make_result(scenario_overrides={'monthly_income': 80_000})
        self.assertEqual(base['recommendation'], 'Покупать')
        self.assertEqual(low['recommendation'], 'Пока не по карману')
        self.assertNotEqual(base['available_cash'], low['available_cash'])

    def test_high_rent_makes_renting_better(self):
        result = make_result(scenario_overrides={'monthly_rent': 35_000})
        self.assertEqual(result['recommendation'], 'Арендовать')
        self.assertIsNone(result['break_even_month'])
        self.assertLess(result['difference'], 0)
        self.assertGreater(result['rent_advantage'], 0)

    def test_rate_changes_recommendation(self):
        cheap = make_result(mortgage_overrides={'annual_rate': 12})
        expensive = make_result(mortgage_overrides={'annual_rate': 16})
        self.assertEqual(cheap['recommendation'], 'Покупать')
        self.assertEqual(expensive['recommendation'], 'Арендовать')
        self.assertGreater(expensive['monthly_payment'], cheap['monthly_payment'])
        self.assertLess(expensive['difference'], cheap['difference'])

    def test_longer_horizon_increases_buy_advantage(self):
        short = make_result(scenario_overrides={'horizon_years': 5})
        long = make_result(scenario_overrides={'horizon_years': 25})
        self.assertGreater(long['difference'], short['difference'])

    def test_npv_equals_discounted_terminal_difference(self):
        result = make_result()
        factor = (1 + result['inputs']['investment_return'] / 100) ** 15
        self.assertAlmostEqual(result['npv_difference'], result['difference'] / factor, delta=1.0)

    def test_real_difference_accounts_for_inflation(self):
        result = make_result()
        factor = (1 + result['inputs']['inflation'] / 100) ** 15
        self.assertAlmostEqual(result['real_difference'], result['difference'] / factor, delta=1.0)

    def test_max_affordable_price_gives_forty_percent_load(self):
        result = make_result()
        price = result['max_affordable_price']
        self.assertGreater(price, 8_000_000)
        check = make_result(property_overrides={'price': price})
        self.assertAlmostEqual(check['affordability_ratio'], 40.0, delta=0.1)

    def test_sensitivity_grid_has_summary(self):
        result = make_result()
        summary = result['sensitivity_summary']
        self.assertEqual(summary['total_cases'], len(result['sensitivity']))
        self.assertEqual(
            summary['buy_wins_cases'],
            sum(1 for row in result['sensitivity'] if row['difference'] > 0),
        )
        self.assertGreaterEqual(summary['best']['difference'], summary['worst']['difference'])

    def test_zero_rate_mortgage_works(self):
        result = make_result(mortgage_overrides={'annual_rate': 0})
        self.assertAlmostEqual(result['monthly_payment'], 6_000_000 / 240, places=2)
        self.assertEqual(len(result['series']), 180)

    def test_reserve_months(self):
        result = make_result()
        housing_costs = result['monthly_payment'] + 541.67 + 6666.67 + 5000
        expected = 500_000 / (60_000 + housing_costs)
        self.assertAlmostEqual(result['reserve_months'], expected, delta=0.1)
