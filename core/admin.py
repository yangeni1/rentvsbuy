from django.contrib import admin

from .models import Calculation, Mortgage, Property, RentScenario


@admin.register(Property)
class PropertyAdmin(admin.ModelAdmin):
    list_display = (
        'title',
        'city',
        'property_type',
        'price',
        'area',
        'expected_appreciation',
        'created_at',
    )
    list_filter = ('city', 'property_type')
    search_fields = ('title', 'city')


@admin.register(Mortgage)
class MortgageAdmin(admin.ModelAdmin):
    list_display = (
        'property',
        'down_payment',
        'annual_rate',
        'term_years',
        'start_date',
    )
    list_filter = ('annual_rate', 'term_years')
    search_fields = ('property__title', 'property__city')
    list_select_related = ('property',)


@admin.register(RentScenario)
class RentScenarioAdmin(admin.ModelAdmin):
    list_display = (
        'property',
        'monthly_rent',
        'horizon_years',
        'monthly_income',
        'monthly_expenses',
        'investment_return',
    )
    list_filter = ('horizon_years', 'investment_return')
    search_fields = ('property__title', 'property__city')
    list_select_related = ('property',)


@admin.register(Calculation)
class CalculationAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'property',
        'recommendation',
        'monthly_payment',
        'affordability_ratio',
        'break_even_month',
        'difference',
        'created_at',
    )
    list_filter = ('recommendation', 'created_at')
    search_fields = ('mortgage__property__title', 'mortgage__property__city', 'recommendation')
    list_select_related = ('mortgage__property',)
    readonly_fields = ('result_json', 'created_at')
