from django.core.paginator import Paginator
from django.db.models import Avg, Count
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import CalculationComparisonForm, MortgageForm, PropertyForm, RentScenarioForm
from .models import Calculation, Property
from .services.api import get_calculation_page, serialize_calculation
from .services.calculator import RentVsBuyCalculator
from .services.charts import build_charts
from .services.comparison import compare_calculations
from .services.export import build_calculation_csv

PROPERTY_INITIAL = {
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

RENT_INITIAL = {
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


def index(request):
    if request.method == 'POST':
        property_form = PropertyForm(request.POST)
        mortgage_form = MortgageForm(request.POST)
        rent_form = RentScenarioForm(request.POST)

        if property_form.is_valid():
            property_obj = property_form.save(commit=False)
            mortgage_form = MortgageForm(request.POST, property=property_obj)

            if mortgage_form.is_valid() and rent_form.is_valid():
                property_obj.save()

                mortgage = mortgage_form.save(commit=False)
                mortgage.property = property_obj
                mortgage.save()

                scenario = rent_form.save(commit=False)
                scenario.property = property_obj
                scenario.save()

                calculator = RentVsBuyCalculator(property_obj, mortgage, scenario)
                result = calculator.calculate()

                calculation = Calculation.objects.create(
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
                return redirect('core:result', pk=calculation.pk)
    else:
        property_form = PropertyForm(initial=PROPERTY_INITIAL)
        mortgage_form = MortgageForm(initial={
            'down_payment': 2_000_000,
            'annual_rate': 12,
            'term_years': 20,
            'start_date': timezone.localdate(),
        })
        rent_form = RentScenarioForm(initial=RENT_INITIAL)

    context = {
        'property_form': property_form,
        'mortgage_form': mortgage_form,
        'rent_form': rent_form,
    }
    return render(request, 'core/index.html', context)


def result(request, pk):
    calculation = get_object_or_404(
        Calculation.objects.select_related(
            'mortgage__property',
            'rent_scenario__property',
        ),
        pk=pk,
    )
    result_data = calculation.result_json
    charts = build_charts(result_data)
    return render(request, 'core/result.html', {
        'calculation': calculation,
        'result': result_data,
        'charts': charts,
    })


def calculation_export(request, pk):
    calculation = get_object_or_404(
        Calculation.objects.select_related('mortgage__property'),
        pk=pk,
    )
    content = build_calculation_csv(calculation).encode('utf-8-sig')
    response = HttpResponse(content, content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename="calculation-{calculation.pk}.csv"'
    return response


def history(request):
    queryset = Calculation.objects.select_related(
        'mortgage__property',
        'rent_scenario__property',
    )

    city = request.GET.get('city', '').strip()
    recommendation = request.GET.get('recommendation', '').strip()
    sort = request.GET.get('sort', '-created_at')

    if city:
        queryset = queryset.filter(mortgage__property__city__icontains=city)
    if recommendation:
        queryset = queryset.filter(recommendation=recommendation)

    allowed_sort = {
        '-created_at',
        'created_at',
        'difference',
        '-difference',
        'monthly_payment',
        '-monthly_payment',
    }
    if sort not in allowed_sort:
        sort = '-created_at'
    queryset = queryset.order_by(sort)

    stats = queryset.aggregate(
        total=Count('id'),
        average_difference=Avg('difference'),
        average_payment=Avg('monthly_payment'),
    )
    recommendation_counts = (
        queryset.values('recommendation')
        .annotate(total=Count('id'))
        .order_by('-total', 'recommendation')
    )

    paginator = Paginator(queryset, 10)
    page_obj = paginator.get_page(request.GET.get('page'))

    cities = (
        Property.objects.values_list('city', flat=True)
        .distinct()
        .order_by('city')
    )
    recommendations = (
        Calculation.objects.values_list('recommendation', flat=True)
        .distinct()
        .order_by('recommendation')
    )

    return render(request, 'core/history.html', {
        'page_obj': page_obj,
        'stats': stats,
        'recommendation_counts': recommendation_counts,
        'cities': cities,
        'recommendations': recommendations,
        'selected_city': city,
        'selected_recommendation': recommendation,
        'selected_sort': sort,
    })


def compare(request):
    form = CalculationComparisonForm(request.GET or None)
    comparison = None
    if form.is_valid():
        left = form.cleaned_data['left']
        right = form.cleaned_data['right']
        comparison = compare_calculations(left, right)
    return render(request, 'core/compare.html', {'form': form, 'comparison': comparison})


def calculation_api_list(request):
    data = get_calculation_page(
        city=request.GET.get('city', '').strip(),
        recommendation=request.GET.get('recommendation', '').strip(),
        sort=request.GET.get('sort', '-created_at'),
        page=request.GET.get('page', 1),
        page_size=request.GET.get('page_size', 10),
    )
    return JsonResponse(data)


def calculation_api_detail(request, pk):
    calculation = get_object_or_404(
        Calculation.objects.select_related('mortgage__property', 'rent_scenario'),
        pk=pk,
    )
    return JsonResponse(serialize_calculation(calculation, include_result=True))


def about(request):
    return render(request, 'core/about.html')
