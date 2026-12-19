from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from django import template

register = template.Library()


@register.filter
def format_unit_cost(value):
    if value is None or value == "":
        return ""

    try:
        number = Decimal(str(value))

        if not number.is_finite():
            return ""

        number = number.quantize(
            Decimal("0.0001"),
            rounding=ROUND_HALF_UP
        )

        return format(number, "f").rstrip("0").rstrip(".")

    except (InvalidOperation, ValueError, TypeError):
        return ""