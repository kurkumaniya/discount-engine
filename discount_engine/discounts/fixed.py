from decimal import Decimal

from ..context import DiscountContext
from .base import Discount, Stage


class FixedDiscount(Discount):
    stage = Stage.FIXED

    def __init__(self, name: str, value: Decimal, threshold: Decimal):
        super().__init__(name)
        self._value = value
        self._threshold = threshold

    def _calculate(self, context: DiscountContext):
        if context.goods_total < self._threshold:
            return None
        return self._value, f"Сумма товаров {context.goods_total} не меньше порога {self._threshold}"
