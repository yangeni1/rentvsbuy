from django import forms

from .models import Mortgage, Property, RentScenario


class BootstrapFormMixin:
    def _apply_bootstrap(self):
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, forms.Select):
                widget.attrs.setdefault('class', 'form-select')
            elif isinstance(widget, forms.CheckboxInput):
                widget.attrs.setdefault('class', 'form-check-input')
            else:
                widget.attrs.setdefault('class', 'form-control')
            if field.required:
                widget.attrs.setdefault('required', True)


class PropertyForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Property
        fields = [
            'title',
            'city',
            'price',
            'area',
            'property_type',
            'expected_appreciation',
            'cadastral_value',
            'property_tax_rate',
            'maintenance_rate',
            'transaction_costs_rate',
        ]
        widgets = {
            'property_type': forms.Select(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()
        self.fields['price'].widget.attrs.update({'step': '1000', 'min': '100000'})
        self.fields['area'].widget.attrs.update({'step': '0.1', 'min': '1'})
        self.fields['expected_appreciation'].widget.attrs.update({'step': '0.1'})
        self.fields['cadastral_value'].widget.attrs.update({'step': '1000'})

    def clean_price(self):
        price = self.cleaned_data['price']
        if price <= 0:
            raise forms.ValidationError('Цена должна быть больше нуля.')
        return price

    def clean_area(self):
        area = self.cleaned_data['area']
        if area <= 0:
            raise forms.ValidationError('Площадь должна быть больше нуля.')
        return area


class MortgageForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Mortgage
        fields = ['down_payment', 'annual_rate', 'term_years', 'start_date']
        widgets = {
            'start_date': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
        }

    def __init__(self, *args, property=None, **kwargs):
        self.property = property
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()
        self.fields['down_payment'].widget.attrs.update({'step': '1000', 'min': '0'})
        self.fields['annual_rate'].widget.attrs.update({'step': '0.1', 'min': '0', 'max': '100'})
        self.fields['term_years'].widget.attrs.update({'min': '1', 'max': '40'})
        if property is not None:
            self.fields['down_payment'].widget.attrs['max'] = property.price - 1

    def clean_down_payment(self):
        down_payment = self.cleaned_data['down_payment']
        if down_payment < 0:
            raise forms.ValidationError('Взнос не может быть отрицательным.')
        if self.property is not None and down_payment >= self.property.price:
            raise forms.ValidationError('Взнос должен быть меньше цены объекта.')
        return down_payment

    def clean_annual_rate(self):
        rate = self.cleaned_data['annual_rate']
        if not 0 <= rate <= 100:
            raise forms.ValidationError('Ставка должна быть от 0 до 100%.')
        return rate

    def clean_term_years(self):
        term = self.cleaned_data['term_years']
        if not 1 <= term <= 40:
            raise forms.ValidationError('Срок должен быть от 1 до 40 лет.')
        return term


class RentScenarioForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = RentScenario
        fields = [
            'monthly_rent',
            'rent_growth_rate',
            'utilities_rented',
            'utilities_owned',
            'horizon_years',
            'monthly_income',
            'income_growth_rate',
            'monthly_expenses',
            'expenses_growth_rate',
            'emergency_fund',
            'investment_return',
            'inflation',
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()
        for name in ('monthly_rent', 'utilities_rented', 'utilities_owned',
                     'monthly_income', 'monthly_expenses', 'emergency_fund'):
            self.fields[name].widget.attrs.update({'step': '1000', 'min': '0'})
        for name in ('rent_growth_rate', 'income_growth_rate',
                     'expenses_growth_rate', 'investment_return', 'inflation'):
            self.fields[name].widget.attrs.update({'step': '0.1'})
        self.fields['horizon_years'].widget.attrs.update({'min': '1', 'max': '40'})

    def clean(self):
        cleaned = super().clean()
        income = cleaned.get('monthly_income')
        expenses = cleaned.get('monthly_expenses')
        rent = cleaned.get('monthly_rent')
        utilities = cleaned.get('utilities_rented')
        horizon = cleaned.get('horizon_years')

        if income is not None and expenses is not None and income <= expenses:
            self.add_error('monthly_income', 'Доход должен быть больше расходов.')

        if (
            income is not None
            and expenses is not None
            and rent is not None
            and utilities is not None
            and income > expenses
            and rent + utilities > income - expenses
        ):
            self.add_error(
                'monthly_rent',
                'Доход минус расходы не покрывает аренду и коммунальные платежи.',
            )

        if rent is not None and rent <= 0:
            self.add_error('monthly_rent', 'Аренда должна быть больше нуля.')

        if horizon is not None and not 1 <= horizon <= 40:
            self.add_error('horizon_years', 'Горизонт должен быть от 1 до 40 лет.')

        return cleaned
