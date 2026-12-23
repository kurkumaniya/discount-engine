"""Работа с деньгами: только Decimal и округление half to even."""
from decimal import ROUND_HALF_EVEN, Decimal, InvalidOperation

from .errors import ValidationError

CENT = Decimal("0.01")
ZERO = Decimal("0.00")


def to_decimal(value, field: str) -> Decimal:
    """Неотрицательное конечное число. float читается через str(), чтобы 0.1 осталось 0.1."""
    if isinstance(value, bool) or not isinstance(value, (int, float, str, Decimal)):
        raise ValidationError(f"{field}: ожидается число, получено {value!r}")
    try:
        result = Decimal(str(value))
    except InvalidOperation:
        raise ValidationError(f"{field}: ожидается число, получено {value!r}") from None
    if not result.is_finite() or result < 0:
        raise ValidationError(f"{field}: значение должно быть неотрицательным числом, получено {value!r}")
    return result


def round_money(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_HALF_EVEN)
