from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from core.models import Calculation, Mortgage, Property, RentScenario

from .factories import create_calculation, mortgage_data, property_data, scenario_data


class IndexViewTests(TestCase):
    def test_get_index_renders_forms(self):
        response = self.client.get(reverse('core:index'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'core/index.html')
        self.assertTemplateUsed(response, 'core/base.html')
        self.assertContains(response, 'name="title"')
        self.assertContains(response, 'name="monthly_income"')
        self.assertContains(response, 'name="csrfmiddlewaretoken"')

    def test_valid_post_creates_calculation_and_redirects(self):
        payload = {**property_data(), **mortgage_data(), **scenario_data()}
        payload['start_date'] = '2026-01-01'
        response = self.client.post(reverse('core:index'), payload)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Calculation.objects.count(), 1)
        self.assertEqual(Property.objects.count(), 1)
        self.assertEqual(Mortgage.objects.count(), 1)
        self.assertEqual(RentScenario.objects.count(), 1)
        calculation = Calculation.objects.get()
        self.assertEqual(calculation.recommendation, 'Покупать')
        result_response = self.client.get(response.url)
        self.assertEqual(result_response.status_code, 200)
        self.assertContains(result_response, 'Покупать')
        self.assertContains(result_response, 'Чистое состояние во времени')
        self.assertContains(result_response, 'plotly')

    def test_post_invalid_mortgage_does_not_save(self):
        payload = {**property_data(), **mortgage_data(down_payment=8_000_000), **scenario_data()}
        payload['start_date'] = '2026-01-01'
        response = self.client.post(reverse('core:index'), payload)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Взнос должен быть меньше цены объекта.')
        self.assertEqual(Calculation.objects.count(), 0)
        self.assertEqual(Property.objects.count(), 0)

    def test_post_invalid_rent_budget_shows_server_error(self):
        payload = {
            **property_data(),
            **mortgage_data(),
            **scenario_data(monthly_rent=180_000),
        }
        payload['start_date'] = '2026-01-01'
        response = self.client.post(reverse('core:index'), payload)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'не покрывает аренду')
        self.assertEqual(Calculation.objects.count(), 0)

    def test_income_change_changes_recommendation(self):
        payload = {**property_data(), **mortgage_data(), **scenario_data()}
        payload['start_date'] = '2026-01-01'
        self.client.post(reverse('core:index'), payload)
        payload['monthly_income'] = 80_000
        payload['monthly_expenses'] = 30_000
        payload['monthly_rent'] = 40_000
        self.client.post(reverse('core:index'), payload)
        recommendations = list(
            Calculation.objects.order_by('pk').values_list('recommendation', flat=True)
        )
        self.assertEqual(recommendations, ['Покупать', 'Пока не по карману'])


class ResultViewTests(TestCase):
    def test_result_page_shows_saved_calculation(self):
        calculation = create_calculation()
        response = self.client.get(reverse('core:result', args=[calculation.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, calculation.result_json['inputs']['property_title'])
        self.assertContains(response, 'Рекомендация')
        self.assertContains(response, 'NPV')

    def test_result_page_returns_404_for_unknown_id(self):
        response = self.client.get(reverse('core:result', args=[999_999]))
        self.assertEqual(response.status_code, 404)

    def test_result_for_rent_scenario(self):
        calculation = create_calculation(scenario_overrides={'monthly_rent': 35_000})
        response = self.client.get(reverse('core:result', args=[calculation.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Арендовать')


class HistoryViewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_demo', verbosity=0)

    def test_history_shows_all_demo_calculations_and_paginates(self):
        self.assertEqual(Calculation.objects.count(), 12)
        response = self.client.get(reverse('core:history'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['stats']['total'], 12)
        self.assertEqual(len(response.context['page_obj'].object_list), 10)
        self.assertEqual(response.context['page_obj'].paginator.num_pages, 2)
        second_page = self.client.get(reverse('core:history'), {'page': 2})
        self.assertEqual(len(second_page.context['page_obj'].object_list), 2)

    def test_history_filters_by_city(self):
        response = self.client.get(reverse('core:history'), {'city': 'Казань'})
        self.assertEqual(response.context['stats']['total'], 2)
        for calculation in response.context['page_obj'].object_list:
            self.assertEqual(calculation.mortgage.property.city, 'Казань')

    def test_history_filters_by_recommendation(self):
        response = self.client.get(reverse('core:history'), {'recommendation': 'Покупать'})
        self.assertEqual(response.context['stats']['total'], 8)
        self.assertEqual(
            response.context['recommendation_counts'].get(recommendation='Покупать')['total'],
            8,
        )

    def test_history_sorts_by_difference(self):
        response = self.client.get(reverse('core:history'), {'sort': '-difference'})
        differences = [item.difference for item in response.context['page_obj'].object_list]
        self.assertEqual(differences, sorted(differences, reverse=True))

    def test_history_ignores_unknown_sort_field(self):
        response = self.client.get(reverse('core:history'), {'sort': 'title'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['selected_sort'], '-created_at')

    def test_history_empty_result(self):
        response = self.client.get(reverse('core:history'), {'city': 'Атлантида'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['stats']['total'], 0)
        self.assertContains(response, 'расчётов нет')


class CompareViewTests(TestCase):
    def test_compare_page_shows_metric_differences(self):
        left = create_calculation(mortgage_overrides={'annual_rate': 10})
        right = create_calculation(
            property_overrides={'title': 'Дом за городом'},
            mortgage_overrides={'annual_rate': 14},
        )
        response = self.client.get(reverse('core:compare'), {'left': left.pk, 'right': right.pk})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Дом за городом')
        self.assertContains(response, 'NPV разницы')
        self.assertEqual(response.context['comparison']['left'], left)
        self.assertEqual(response.context['comparison']['right'], right)

    def test_compare_page_rejects_the_same_calculation(self):
        calculation = create_calculation()
        response = self.client.get(
            reverse('core:compare'),
            {'left': calculation.pk, 'right': calculation.pk},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Выберите два разных расчёта.')


class AboutViewTests(TestCase):
    def test_about_page(self):
        response = self.client.get(reverse('core:about'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'core/about.html')
        self.assertContains(response, 'Property')
        self.assertContains(response, 'Mortgage')
