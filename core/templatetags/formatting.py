from django import template

register = template.Library()


def _format_number(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return '0'
    formatted = f'{number:,.0f}'.replace(',', ' ')
    return formatted


@register.filter
def money(value):
    return f'{_format_number(value)} ₽'


@register.filter
def signed_money(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return '0 ₽'
    sign = '+' if number > 0 else ''
    return f'{sign}{_format_number(number)} ₽'


@register.filter
def percent(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return '0%'
    return f'{number:.1f}%'
