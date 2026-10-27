from decimal import Decimal, InvalidOperation
from django import template

register = template.Library()


@register.filter
def points(value):
    if value is None:
        return "—"
    try:
        return format(Decimal(str(value)).normalize(), "f").replace(".", ",")
    except InvalidOperation:
        return value


@register.filter
def pluralize_ru(value, forms):
    variants = forms.split(",")
    number = abs(int(value or 0))
    if 11 <= number % 100 <= 14:
        return variants[2]
    if number % 10 == 1:
        return variants[0]
    if 2 <= number % 10 <= 4:
        return variants[1]
    return variants[2]
