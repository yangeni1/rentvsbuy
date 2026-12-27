from django.core.paginator import Paginator
from django.urls import reverse

from ..models import Calculation

ALLOWED_SORTS = {
    '-created_at',
    'created_at',
    'difference',
    '-difference',
    'monthly_payment',
    '-monthly_payment',
}


def serialize_calculation(calculation, include_result=False):
    property_obj = calculation.mortgage.property
    data = {
        'id': calculation.id,
        'created_at': calculation.created_at.isoformat(),
        'property': {
            'title': property_obj.title,
            'city': property_obj.city,
            'price': property_obj.price,
            'area': property_obj.area,
            'property_type': property_obj.property_type,
        },
        'recommendation': calculation.recommendation,
        'monthly_payment': calculation.monthly_payment,
        'affordability_ratio': calculation.affordability_ratio,
        'break_even_month': calculation.break_even_month,
        'buy_net_worth': calculation.buy_net_worth,
        'rent_net_worth': calculation.rent_net_worth,
        'difference': calculation.difference,
        'npv_difference': calculation.npv_difference,
        'url': reverse('core:result', args=[calculation.pk]),
    }
    if include_result:
        data['mortgage'] = {
            'down_payment': calculation.mortgage.down_payment,
            'annual_rate': calculation.mortgage.annual_rate,
            'term_years': calculation.mortgage.term_years,
            'start_date': calculation.mortgage.start_date.isoformat(),
        }
        scenario = calculation.rent_scenario
        data['rent_scenario'] = {
            'monthly_rent': scenario.monthly_rent,
            'horizon_years': scenario.horizon_years,
            'monthly_income': scenario.monthly_income,
            'monthly_expenses': scenario.monthly_expenses,
            'investment_return': scenario.investment_return,
            'inflation': scenario.inflation,
        }
        data['result'] = calculation.result_json
    return data


def get_calculation_queryset(city='', recommendation='', sort='-created_at'):
    queryset = Calculation.objects.select_related(
        'mortgage__property',
        'rent_scenario',
    )
    if city:
        queryset = queryset.filter(mortgage__property__city__icontains=city)
    if recommendation:
        queryset = queryset.filter(recommendation=recommendation)
    if sort not in ALLOWED_SORTS:
        sort = '-created_at'
    return queryset.order_by(sort)


def get_calculation_page(*, city='', recommendation='', sort='-created_at', page=1, page_size=10):
    try:
        page_number = max(int(page), 1)
    except (TypeError, ValueError):
        page_number = 1
    try:
        per_page = min(max(int(page_size), 1), 50)
    except (TypeError, ValueError):
        per_page = 10

    paginator = Paginator(
        get_calculation_queryset(city, recommendation, sort),
        per_page,
    )
    page_obj = paginator.get_page(page_number)
    return {
        'count': paginator.count,
        'page': page_obj.number,
        'page_size': per_page,
        'pages': paginator.num_pages,
        'results': [serialize_calculation(item) for item in page_obj.object_list],
    }
