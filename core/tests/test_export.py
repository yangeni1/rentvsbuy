import csv
from io import StringIO

from django.test import TestCase
from django.urls import reverse

from .factories import create_calculation


def read_rows(response):
    return list(csv.reader(StringIO(response.content.decode('utf-8-sig')), delimiter=';'))


def section_rows(rows, title):
    start = rows.index([title]) + 1
    end = start
    while end < len(rows) and rows[end]:
        end += 1
    return rows[start:end]


class CalculationExportTests(TestCase):
    def setUp(self):
        self.calculation = create_calculation()

    def export(self, calculation=None):
        return self.client.get(
            reverse('core:calculation_export', args=[(calculation or self.calculation).pk]),
        )

    def test_export_returns_csv_attachment_with_bom(self):
        response = self.export()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'text/csv; charset=utf-8')
        self.assertEqual(
            response['Content-Disposition'],
            f'attachment; filename="calculation-{self.calculation.pk}.csv"',
        )
        self.assertTrue(response.content.startswith(b'\xef\xbb\xbf'))

    def test_export_contains_header_and_parameters(self):
        rows = read_rows(self.export())
        self.assertEqual(rows[0], [f'Расчёт #{self.calculation.pk}'])
        self.assertEqual(rows[2], ['Объект', self.calculation.property.title])
        self.assertEqual(rows[3], ['Город', self.calculation.property.city])
        self.assertEqual(rows[4], ['Рекомендация', self.calculation.recommendation])
        parameters = dict(section_rows(rows, 'Параметры расчёта'))
        self.assertEqual(parameters['Цена объекта, ₽'], '8000000')
        self.assertEqual(parameters['Горизонт, лет'], '15')

    def test_export_contains_main_metrics(self):
        rows = read_rows(self.export())
        metrics = dict(section_rows(rows, 'Основные метрики'))
        result = self.calculation.result_json
        self.assertEqual(metrics['Платёж по ипотеке, ₽'], f"{result['monthly_payment']:.2f}")
        self.assertEqual(metrics['NPV разницы, ₽'], f"{result['npv_difference']:.2f}")
        self.assertEqual(metrics['Точка безубыточности, мес.'], str(result['break_even_month']))

    def test_export_contains_sensitivity_grid(self):
        rows = read_rows(self.export())
        sensitivity = section_rows(rows, 'Чувствительность к ставке и горизонту')
        self.assertEqual(sensitivity[0], ['Горизонт, лет', 'Ставка, %', 'Разница, ₽', 'Вывод'])
        self.assertEqual(len(sensitivity) - 1, len(self.calculation.result_json['sensitivity']))
        for row in sensitivity[1:]:
            self.assertEqual(row[3], 'покупка' if float(row[2]) > 0 else 'аренда')

    def test_export_contains_monthly_series(self):
        rows = read_rows(self.export())
        series = section_rows(rows, 'Серия по месяцам')
        months = len(self.calculation.result_json['series'])
        self.assertEqual(len(series) - 1, months)
        self.assertEqual(series[0][0], 'Месяц')
        self.assertEqual(series[1][0], '1')
        self.assertEqual(series[-1][0], str(months))

    def test_export_returns_404_for_unknown_calculation(self):
        response = self.client.get(reverse('core:calculation_export', args=[999_999]))
        self.assertEqual(response.status_code, 404)

    def test_result_page_links_to_export(self):
        response = self.client.get(reverse('core:result', args=[self.calculation.pk]))
        self.assertContains(response, reverse('core:calculation_export', args=[self.calculation.pk]))
        self.assertContains(response, 'Экспорт CSV')
