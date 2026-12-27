from django import forms

from .models import Calculation, Mortgage, Property, RentScenario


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
        if self.property is not None and down_payment >= self.property.price:
            raise forms.ValidationError('Взнос должен быть меньше цены объекта.')
        return down_payment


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


class CalculationComparisonForm(forms.Form):
    left = forms.ModelChoiceField(queryset=Calculation.objects.none(), label='Расчёт слева')
    right = forms.ModelChoiceField(queryset=Calculation.objects.none(), label='Расчёт справа')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        calculations = Calculation.objects.select_related('mortgage__property').order_by('-created_at')
        for field in self.fields.values():
            field.queryset = calculations
            field.widget.attrs['class'] = 'form-select'

    def clean(self):
        cleaned_data = super().clean()
        left = cleaned_data.get('left')
        right = cleaned_data.get('right')
        if left and right and left.pk == right.pk:
            raise forms.ValidationError('Выберите два разных расчёта.')
        return cleaned_data
