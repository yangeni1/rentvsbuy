import csv
from io import StringIO

from django.utils import timezone

DELIMITER = ';'

INPUT_ROWS = (
    ('Цена объекта, ₽', 'price'),
    ('Первоначальный взнос, ₽', 'down_payment'),
    ('Ставка, % годовых', 'annual_rate'),
    ('Срок ипотеки, лет', 'term_years'),
    ('Аренда, ₽ в месяц', 'monthly_rent'),
    ('Горизонт, лет', 'horizon_years'),
    ('Доход, ₽ в месяц', 'monthly_income'),
    ('Расходы, ₽ в месяц', 'monthly_expenses'),
    ('Резервный фонд, ₽', 'emergency_fund'),
    ('Доходность инвестиций, %', 'investment_return'),
    ('Инфляция, %', 'inflation'),
)

METRIC_ROWS = (
    ('Платёж по ипотеке, ₽', 'monthly_payment'),
    ('Нагрузка на доход, %', 'affordability_ratio'),
    ('Точка безубыточности, мес.', 'break_even_month'),
    ('Чистое состояние при покупке, ₽', 'buy_net_worth'),
    ('Чистое состояние при аренде, ₽', 'rent_net_worth'),
    ('Разница «покупка минус аренда», ₽', 'difference'),
    ('NPV разницы, ₽', 'npv_difference'),
    ('Реальная разница, ₽', 'real_difference'),
    ('Свободные деньги в месяц, ₽', 'available_cash'),
    ('Максимальная цена при нагрузке 40%, ₽', 'max_affordable_price'),
    ('Резерв покрывает расходы, мес.', 'reserve_months'),
)

SERIES_COLUMNS = (
    ('Месяц', 'month'),
    ('Чистое состояние: покупка, ₽', 'buy_net_worth'),
    ('Чистое состояние: аренда, ₽', 'rent_net_worth'),
    ('Стоимость объекта, ₽', 'property_value'),
    ('Остаток долга, ₽', 'remaining_debt'),
    ('Расходы: покупка, ₽', 'buy_costs'),
    ('Расходы: аренда, ₽', 'rent_costs'),
    ('Проценты по ипотеке, ₽', 'interest'),
)


def format_number(value):
    if value is None:
        return ''
    if isinstance(value, int):
        return str(value)
    return f'{value:.2f}'


def build_calculation_csv(calculation):
    result = calculation.result_json or {}
    inputs = result.get('inputs', {})
    property_obj = calculation.mortgage.property

    buffer = StringIO()
    writer = csv.writer(buffer, delimiter=DELIMITER, lineterminator='\r\n')

    writer.writerow([f'Расчёт #{calculation.pk}'])
    writer.writerow(['Дата', timezone.localtime(calculation.created_at).strftime('%d.%m.%Y %H:%M')])
    writer.writerow(['Объект', property_obj.title])
    writer.writerow(['Город', property_obj.city])
    writer.writerow(['Рекомендация', calculation.recommendation])
    writer.writerow([])

    writer.writerow(['Параметры расчёта'])
    for label, key in INPUT_ROWS:
        writer.writerow([label, format_number(inputs.get(key))])
    writer.writerow([])

    writer.writerow(['Основные метрики'])
    for label, key in METRIC_ROWS:
        writer.writerow([label, format_number(result.get(key))])
    writer.writerow([])

    writer.writerow(['Чувствительность к ставке и горизонту'])
    writer.writerow(['Горизонт, лет', 'Ставка, %', 'Разница, ₽', 'Вывод'])
    for row in result.get('sensitivity', []):
        difference = row.get('difference')
        verdict = 'покупка' if difference and difference > 0 else 'аренда'
        writer.writerow([
            format_number(row.get('horizon_years')),
            format_number(row.get('annual_rate')),
            format_number(difference),
            verdict,
        ])
    writer.writerow([])

    writer.writerow(['Серия по месяцам'])
    writer.writerow([label for label, _ in SERIES_COLUMNS])
    for row in result.get('series', []):
        writer.writerow([format_number(row.get(key)) for _, key in SERIES_COLUMNS])

    return buffer.getvalue()
