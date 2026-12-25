from __future__ import annotations

from typing import Any

import pandas as pd


def annuity_payment(principal: float, annual_rate: float, term_years: int) -> float:
    months = int(term_years) * 12
    if principal <= 0 or months <= 0:
        return 0.0

    monthly_rate = annual_rate / 100 / 12
    if monthly_rate == 0:
        return principal / months

    factor = (1 + monthly_rate) ** months
    return principal * monthly_rate * factor / (factor - 1)


def max_loan_for_payment(payment: float, annual_rate: float, term_years: int) -> float:
    months = int(term_years) * 12
    if payment <= 0 or months <= 0:
        return 0.0

    monthly_rate = annual_rate / 100 / 12
    if monthly_rate == 0:
        return payment * months

    factor = (1 + monthly_rate) ** months
    return payment * (factor - 1) / (monthly_rate * factor)


def build_schedule(principal: float, annual_rate: float, term_years: int) -> list[dict[str, float]]:
    months = int(term_years) * 12
    if principal <= 0 or months <= 0:
        return []

    payment = annuity_payment(principal, annual_rate, term_years)
    monthly_rate = annual_rate / 100 / 12
    balance = principal
    schedule = []

    for month in range(1, months + 1):
        interest = balance * monthly_rate
        if month == months:
            principal_part = balance
            payment_month = principal_part + interest
        else:
            principal_part = payment - interest
            payment_month = payment

        balance = max(balance - principal_part, 0)
        schedule.append({
            'month': month,
            'payment': payment_month,
            'interest': interest,
            'principal': principal_part,
            'balance': balance,
        })

    return schedule


def monthly_rate(annual_percent: float) -> float:
    return (1 + annual_percent / 100) ** (1 / 12) - 1


class RentVsBuyCalculator:
    def __init__(self, property_obj: Any, mortgage: Any, scenario: Any):
        self.property = property_obj
        self.mortgage = mortgage
        self.scenario = scenario

        self.months = int(scenario.horizon_years) * 12
        self.transaction_costs = property_obj.price * property_obj.transaction_costs_rate / 100
        self.initial_rent_portfolio = mortgage.down_payment + self.transaction_costs

        self.monthly_tax = (
            property_obj.cadastral_value * property_obj.property_tax_rate / 100 / 12
        )
        self.monthly_maintenance = (
            property_obj.price * property_obj.maintenance_rate / 100 / 12
        )

    def _simulate(self, months: int, annual_rate: float) -> dict[str, Any]:
        schedule = build_schedule(
            self.mortgage.principal,
            annual_rate,
            self.mortgage.term_years,
        )
        payment = annuity_payment(
            self.mortgage.principal,
            annual_rate,
            self.mortgage.term_years,
        )

        income = self.scenario.monthly_income
        expenses = self.scenario.monthly_expenses
        rent = self.scenario.monthly_rent
        property_value = self.property.price

        buy_portfolio = 0.0
        rent_portfolio = self.initial_rent_portfolio

        income_growth = monthly_rate(self.scenario.income_growth_rate)
        expenses_growth = monthly_rate(self.scenario.expenses_growth_rate)
        rent_growth = monthly_rate(self.scenario.rent_growth_rate)
        appreciation = monthly_rate(self.property.expected_appreciation)
        investment_growth = monthly_rate(self.scenario.investment_return)
        discount_rate = monthly_rate(self.scenario.investment_return)
        inflation_rate = self.scenario.inflation / 100

        break_even_month = None
        series = []
        npv_difference = -self.initial_rent_portfolio

        for month in range(1, months + 1):
            in_schedule = month <= len(schedule)
            remaining_debt = schedule[month - 1]['balance'] if in_schedule else 0.0
            interest = schedule[month - 1]['interest'] if in_schedule else 0.0

            buy_costs = payment if in_schedule else 0.0
            buy_costs += self.monthly_tax + self.monthly_maintenance + self.scenario.utilities_owned
            buy_free_cash = income - expenses - buy_costs
            buy_portfolio = buy_portfolio * (1 + investment_growth) + buy_free_cash

            rent_costs = rent + self.scenario.utilities_rented
            rent_free_cash = income - expenses - rent_costs
            rent_portfolio = rent_portfolio * (1 + investment_growth) + rent_free_cash

            property_value *= 1 + appreciation
            buy_net_worth = property_value + buy_portfolio - remaining_debt
            rent_net_worth = rent_portfolio

            npv_difference += (rent_costs - buy_costs) / ((1 + discount_rate) ** month)

            if break_even_month is None and buy_net_worth >= rent_net_worth:
                break_even_month = month

            series.append({
                'month': month,
                'buy_net_worth': round(buy_net_worth, 2),
                'rent_net_worth': round(rent_net_worth, 2),
                'property_value': round(property_value, 2),
                'remaining_debt': round(remaining_debt, 2),
                'buy_costs': round(buy_costs, 2),
                'rent_costs': round(rent_costs, 2),
                'interest': round(interest, 2),
            })

            income *= 1 + income_growth
            expenses *= 1 + expenses_growth
            rent *= 1 + rent_growth

        buy_net_worth = series[-1]['buy_net_worth']
        rent_net_worth = series[-1]['rent_net_worth']
        difference = buy_net_worth - rent_net_worth
        final_equity = property_value - remaining_debt
        npv_difference += final_equity / ((1 + discount_rate) ** months)
        real_difference = difference / ((1 + inflation_rate) ** (months / 12))

        return {
            'months': months,
            'payment': payment,
            'schedule': schedule,
            'series': series,
            'break_even_month': break_even_month,
            'buy_net_worth': buy_net_worth,
            'rent_net_worth': rent_net_worth,
            'difference': difference,
            'npv_difference': npv_difference,
            'real_difference': real_difference,
        }

    def _sensitivity(self) -> tuple[list[dict[str, float]], dict[str, Any]]:
        horizons = sorted({5, 10, 15, 20, 30, self.scenario.horizon_years})
        horizons = [h for h in horizons if 1 <= h <= 40]
        rates = sorted({
            max(0.0, self.mortgage.annual_rate - 2),
            self.mortgage.annual_rate,
            self.mortgage.annual_rate + 2,
            min(100.0, self.mortgage.annual_rate + 4),
        })

        rows = []
        for horizon in horizons:
            for rate in rates:
                result = self._simulate(horizon * 12, rate)
                rows.append({
                    'horizon_years': horizon,
                    'annual_rate': round(rate, 2),
                    'difference': round(result['difference'], 2),
                })

        frame = pd.DataFrame(rows)
        best = frame.loc[frame['difference'].idxmax()]
        worst = frame.loc[frame['difference'].idxmin()]
        summary = {
            'best': {
                'horizon_years': int(best['horizon_years']),
                'annual_rate': float(best['annual_rate']),
                'difference': round(float(best['difference']), 2),
            },
            'worst': {
                'horizon_years': int(worst['horizon_years']),
                'annual_rate': float(worst['annual_rate']),
                'difference': round(float(worst['difference']), 2),
            },
            'buy_wins_cases': int((frame['difference'] > 0).sum()),
            'total_cases': int(len(frame)),
        }
        return rows, summary

    def calculate(self) -> dict[str, Any]:
        result = self._simulate(self.months, self.mortgage.annual_rate)

        ownership_costs = (
            self.monthly_tax
            + self.monthly_maintenance
            + self.scenario.utilities_owned
        )
        housing_costs = result['payment'] + ownership_costs
        affordability_ratio = housing_costs / self.scenario.monthly_income * 100
        available_cash = self.scenario.monthly_income - self.scenario.monthly_expenses - housing_costs
        reserve_months = 0.0
        if self.scenario.monthly_expenses + housing_costs > 0:
            reserve_months = (
                self.scenario.emergency_fund
                / (self.scenario.monthly_expenses + housing_costs)
            )

        if affordability_ratio < 40 and available_cash >= 0:
            affordability_status = 'Комфортно'
        elif affordability_ratio <= 50 and available_cash >= 0:
            affordability_status = 'На границе'
        else:
            affordability_status = 'Рискованно'

        break_even = result['break_even_month']
        break_even_years = round(break_even / 12, 1) if break_even else None
        difference = result['difference']

        if affordability_status == 'Рискованно':
            recommendation = 'Пока не по карману'
        elif difference > 0 and break_even is not None and break_even <= self.months:
            recommendation = 'Покупать'
        else:
            recommendation = 'Арендовать'

        max_payment = self.scenario.monthly_income * 0.4
        loan_factor = max_loan_for_payment(
            1.0,
            self.mortgage.annual_rate,
            self.mortgage.term_years,
        )
        maintenance_per_ruble = self.property.maintenance_rate / 100 / 12
        payment_budget = (
            max_payment
            - self.scenario.utilities_owned
            - self.monthly_tax
        )
        if payment_budget > 0 and loan_factor > 0:
            max_affordable_price = (
                self.mortgage.down_payment + payment_budget * loan_factor
            ) / (1 + maintenance_per_ruble * loan_factor)
        else:
            max_affordable_price = 0.0

        sensitivity, sensitivity_summary = self._sensitivity()

        first_month = result['schedule'][0] if result['schedule'] else None
        cost_structure = {
            'principal': round(first_month['principal'], 2) if first_month else 0,
            'interest': round(first_month['interest'], 2) if first_month else 0,
            'tax': round(self.monthly_tax, 2),
            'maintenance': round(self.monthly_maintenance, 2),
            'utilities': round(self.scenario.utilities_owned, 2),
        }

        return {
            'monthly_payment': round(result['payment'], 2),
            'affordability_ratio': round(affordability_ratio, 2),
            'affordability_status': affordability_status,
            'available_cash': round(available_cash, 2),
            'max_affordable_price': round(max_affordable_price, 2),
            'reserve_months': round(reserve_months, 1),
            'break_even_month': break_even,
            'break_even_years': break_even_years,
            'buy_net_worth': round(result['buy_net_worth'], 2),
            'rent_net_worth': round(result['rent_net_worth'], 2),
            'difference': round(difference, 2),
            'rent_advantage': round(-difference, 2),
            'npv_difference': round(result['npv_difference'], 2),
            'real_difference': round(result['real_difference'], 2),
            'recommendation': recommendation,
            'series': result['series'],
            'cost_structure': cost_structure,
            'sensitivity': sensitivity,
            'sensitivity_summary': sensitivity_summary,
            'inputs': {
                'property_title': self.property.title,
                'city': self.property.city,
                'price': self.property.price,
                'down_payment': self.mortgage.down_payment,
                'annual_rate': self.mortgage.annual_rate,
                'term_years': self.mortgage.term_years,
                'monthly_rent': self.scenario.monthly_rent,
                'horizon_years': self.scenario.horizon_years,
                'monthly_income': self.scenario.monthly_income,
                'monthly_expenses': self.scenario.monthly_expenses,
                'emergency_fund': self.scenario.emergency_fund,
                'investment_return': self.scenario.investment_return,
                'inflation': self.scenario.inflation,
            },
        }
