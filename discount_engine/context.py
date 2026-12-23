"""Изменяемое состояние ровно одного расчёта."""
from decimal import Decimal

from .models import AppliedDiscount, Order
from .money import ZERO


def normalize_code(code: str | None) -> str | None:
    """Коды сравниваются без учёта регистра и пробелов по краям."""
    if code is None:
        return None
    return code.strip().casefold() or None


class DiscountContext:
    def __init__(self, order: Order):
        self.order = order
        self.goods_total: Decimal = sum((i.total for i in order.items), ZERO)
        self.delivery_cost: Decimal = order.delivery_cost
        self.applied_discounts: list[AppliedDiscount] = []
        self.applied_promo_code: str | None = None
        # Категории, уже получившие количественную скидку.
        self.discounted_categories: set[str] = set()
        self.is_simulation = False

    @property
    def entered_promo_code(self) -> str | None:
        return self.order.promo_code

    def fork(self) -> "DiscountContext":
        """Независимая копия для пробного расчёта выгоды."""
        copy = DiscountContext(self.order)
        copy.goods_total = self.goods_total
        copy.delivery_cost = self.delivery_cost
        copy.applied_discounts = list(self.applied_discounts)
        copy.applied_promo_code = self.applied_promo_code
        copy.discounted_categories = set(self.discounted_categories)
        copy.is_simulation = True
        return copy
