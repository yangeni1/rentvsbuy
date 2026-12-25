from functools import cached_property

from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone

from .services.calculator import annuity_payment


class Property(models.Model):
    APARTMENT = 'apartment'
    HOUSE = 'house'
    TOWNHOUSE = 'townhouse'
    TYPE_CHOICES = [
        (APARTMENT, 'Квартира'),
        (HOUSE, 'Дом'),
        (TOWNHOUSE, 'Таунхаус'),
    ]

    title = models.CharField(max_length=200, verbose_name='Название')

    city = models.CharField(max_length=100, verbose_name='Город')

    price = models.FloatField(
        validators=[MinValueValidator(100_000)],
        verbose_name='Цена',
        help_text='Цена объекта, ₽',
    )

    area = models.FloatField(
        validators=[MinValueValidator(1)],
        verbose_name='Площадь',
        help_text='Площадь, м²',
    )

    property_type = models.CharField(
        max_length=20,
        choices=TYPE_CHOICES,
        default=APARTMENT,
        verbose_name='Тип объекта',
    )

    expected_appreciation = models.FloatField(
        default=5,
        validators=[MinValueValidator(-50), MaxValueValidator(50)],
        verbose_name='Рост цены, % в год',
        help_text='Ожидаемый рост цены, % в год',
    )

    cadastral_value = models.FloatField(
        default=0,
        validators=[MinValueValidator(0)],
        verbose_name='Кадастровая стоимость',
        help_text='Кадастровая стоимость, ₽',
    )

    property_tax_rate = models.FloatField(
        default=0.1,
        validators=[MinValueValidator(0), MaxValueValidator(10)],
        verbose_name='Налог на имущество, % в год',
        help_text='Налог на имущество, % от кадастровой стоимости в год',
    )

    maintenance_rate = models.FloatField(
        default=1,
        validators=[MinValueValidator(0), MaxValueValidator(20)],
        verbose_name='Содержание, % в год',
        help_text='Содержание и ремонт, % от цены в год',
    )

    transaction_costs_rate = models.FloatField(
        default=2,
        validators=[MinValueValidator(0), MaxValueValidator(20)],
        verbose_name='Расходы на сделку, %',
        help_text='Разовые расходы на сделку, % от цены',
    )

    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Создано')

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Объект недвижимости'
        verbose_name_plural = 'Объекты недвижимости'
        constraints = [
            models.CheckConstraint(check=models.Q(price__gte=100_000), name='property_price_min'),
            models.CheckConstraint(check=models.Q(area__gt=0), name='property_area_positive'),
            models.CheckConstraint(
                check=models.Q(expected_appreciation__gte=-50, expected_appreciation__lte=50),
                name='property_appreciation_range',
            ),
            models.CheckConstraint(
                check=models.Q(property_tax_rate__gte=0, property_tax_rate__lte=10),
                name='property_tax_rate_range',
            ),
            models.CheckConstraint(
                check=models.Q(maintenance_rate__gte=0, maintenance_rate__lte=20),
                name='property_maintenance_rate_range',
            ),
            models.CheckConstraint(
                check=models.Q(transaction_costs_rate__gte=0, transaction_costs_rate__lte=20),
                name='property_transaction_costs_range',
            ),
        ]

    def __str__(self):
        return f'{self.title}, {self.city}'

    def get_absolute_url(self):
        return reverse('core:index')


class Mortgage(models.Model):
    property = models.ForeignKey(
        Property,
        on_delete=models.CASCADE,
        related_name='mortgages',
        verbose_name='Объект',
    )

    down_payment = models.FloatField(
        validators=[MinValueValidator(0)],
        verbose_name='Первоначальный взнос',
        help_text='Первоначальный взнос, ₽',
    )

    annual_rate = models.FloatField(
        default=12,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        verbose_name='Ставка, % годовых',
        help_text='Ставка по ипотеке, % в год',
    )

    term_years = models.PositiveIntegerField(
        default=20,
        validators=[MinValueValidator(1), MaxValueValidator(40)],
        verbose_name='Срок ипотеки, лет',
        help_text='Срок ипотеки, лет',
    )

    start_date = models.DateField(default=timezone.localdate, verbose_name='Дата начала')

    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Создано')

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Ипотека'
        verbose_name_plural = 'Ипотеки'
        constraints = [
            models.CheckConstraint(check=models.Q(down_payment__gte=0), name='mortgage_down_payment_min'),
            models.CheckConstraint(
                check=models.Q(annual_rate__gte=0, annual_rate__lte=100),
                name='mortgage_rate_range',
            ),
            models.CheckConstraint(
                check=models.Q(term_years__gte=1, term_years__lte=40),
                name='mortgage_term_range',
            ),
        ]

    def __str__(self):
        return f'Ипотека на {self.property.title}'

    @cached_property
    def principal(self):
        return max(self.property.price - self.down_payment, 0)

    def monthly_payment(self):
        return annuity_payment(self.principal, self.annual_rate, self.term_years)

    def clean(self):
        if self.property_id and self.down_payment is not None and self.down_payment >= self.property.price:
            raise ValidationError({
                'down_payment': 'Первоначальный взнос должен быть меньше цены объекта.',
            })

        if self.down_payment is not None and self.down_payment < 0:
            raise ValidationError({'down_payment': 'Взнос не может быть отрицательным.'})

        if self.term_years is not None and not 1 <= self.term_years <= 40:
            raise ValidationError({'term_years': 'Срок ипотеки должен быть от 1 до 40 лет.'})


class RentScenario(models.Model):
    property = models.ForeignKey(
        Property,
        on_delete=models.CASCADE,
        related_name='rent_scenarios',
        verbose_name='Объект',
    )

    monthly_rent = models.FloatField(
        validators=[MinValueValidator(1_000)],
        verbose_name='Аренда, ₽ в месяц',
        help_text='Аренда похожего жилья, ₽ в месяц',
    )

    rent_growth_rate = models.FloatField(
        default=5,
        validators=[MinValueValidator(-50), MaxValueValidator(50)],
        verbose_name='Рост аренды, % в год',
        help_text='Рост аренды, % в год',
    )

    utilities_rented = models.FloatField(
        default=3_000,
        validators=[MinValueValidator(0)],
        verbose_name='ЖКХ при аренде, ₽ в месяц',
        help_text='Коммунальные платежи при аренде, ₽ в месяц',
    )

    utilities_owned = models.FloatField(
        default=5_000,
        validators=[MinValueValidator(0)],
        verbose_name='ЖКХ в своей квартире, ₽ в месяц',
        help_text='Коммунальные платежи в своей квартире, ₽ в месяц',
    )

    horizon_years = models.PositiveIntegerField(
        default=15,
        validators=[MinValueValidator(1), MaxValueValidator(40)],
        verbose_name='Горизонт, лет',
        help_text='Горизонт сравнения, лет',
    )

    monthly_income = models.FloatField(
        validators=[MinValueValidator(1)],
        verbose_name='Доход, ₽ в месяц',
        help_text='Чистый доход, ₽ в месяц',
    )

    income_growth_rate = models.FloatField(
        default=5,
        validators=[MinValueValidator(-50), MaxValueValidator(50)],
        verbose_name='Рост дохода, % в год',
        help_text='Рост дохода, % в год',
    )

    monthly_expenses = models.FloatField(
        default=30_000,
        validators=[MinValueValidator(0)],
        verbose_name='Расходы, ₽ в месяц',
        help_text='Расходы кроме жилья, ₽ в месяц',
    )

    expenses_growth_rate = models.FloatField(
        default=4,
        validators=[MinValueValidator(-50), MaxValueValidator(50)],
        verbose_name='Рост расходов, % в год',
        help_text='Рост расходов, % в год',
    )

    emergency_fund = models.FloatField(
        default=0,
        validators=[MinValueValidator(0)],
        verbose_name='Резервный фонд, ₽',
        help_text='Резерв, ₽',
    )

    investment_return = models.FloatField(
        default=8,
        validators=[MinValueValidator(0), MaxValueValidator(50)],
        verbose_name='Доходность инвестиций, % в год',
        help_text='Доходность инвестиций, % в год',
    )

    inflation = models.FloatField(
        default=4,
        validators=[MinValueValidator(0), MaxValueValidator(50)],
        verbose_name='Инфляция, % в год',
        help_text='Инфляция, % в год',
    )

    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Создано')

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Сценарий аренды'
        verbose_name_plural = 'Сценарии аренды'
        constraints = [
            models.CheckConstraint(check=models.Q(monthly_rent__gte=1_000), name='rent_monthly_min'),
            models.CheckConstraint(check=models.Q(monthly_income__gt=0), name='rent_income_positive'),
            models.CheckConstraint(
                check=models.Q(horizon_years__gte=1, horizon_years__lte=40),
                name='rent_horizon_range',
            ),
            models.CheckConstraint(
                check=models.Q(utilities_rented__gte=0, utilities_owned__gte=0),
                name='rent_utilities_non_negative',
            ),
        ]

    def __str__(self):
        return f'Аренда {self.property.city} за {self.monthly_rent:,.0f} ₽/мес'

    def clean(self):
        has_income = self.monthly_income is not None and self.monthly_expenses is not None
        has_rent = self.monthly_rent is not None and self.utilities_rented is not None

        if has_income and self.monthly_income <= self.monthly_expenses:
            raise ValidationError({
                'monthly_income': 'Доход должен быть больше расходов.',
            })

        if (
            has_income
            and has_rent
            and self.monthly_income > self.monthly_expenses
            and self.monthly_rent + self.utilities_rented > self.monthly_income - self.monthly_expenses
        ):
            raise ValidationError({
                'monthly_rent': 'Доход минус расходы не покрывает аренду и коммунальные платежи.',
            })

        if self.horizon_years is not None and not 1 <= self.horizon_years <= 40:
            raise ValidationError({'horizon_years': 'Горизонт должен быть от 1 до 40 лет.'})

        if self.monthly_rent is not None and self.monthly_rent <= 0:
            raise ValidationError({'monthly_rent': 'Аренда должна быть больше нуля.'})


class Calculation(models.Model):
    mortgage = models.ForeignKey(
        Mortgage,
        on_delete=models.CASCADE,
        related_name='calculations',
        verbose_name='Ипотека',
    )

    rent_scenario = models.ForeignKey(
        RentScenario,
        on_delete=models.CASCADE,
        related_name='calculations',
        verbose_name='Сценарий аренды',
    )

    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Создано')

    monthly_payment = models.FloatField(verbose_name='Платёж по ипотеке, ₽')

    affordability_ratio = models.FloatField(verbose_name='Нагрузка на доход, %')

    break_even_month = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name='Безубыточность, мес.',
    )

    buy_net_worth = models.FloatField(verbose_name='Чистое состояние: покупка, ₽')

    rent_net_worth = models.FloatField(verbose_name='Чистое состояние: аренда, ₽')

    difference = models.FloatField(verbose_name='Разница, ₽')

    npv_difference = models.FloatField(verbose_name='NPV разницы, ₽')

    recommendation = models.CharField(max_length=120, verbose_name='Рекомендация')

    result_json = models.JSONField(default=dict, verbose_name='Результат расчёта')

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Расчёт'
        verbose_name_plural = 'Расчёты'

    def __str__(self):
        return f'{self.mortgage.property.title}: {self.recommendation}'

    @property
    def property(self):
        return self.mortgage.property
