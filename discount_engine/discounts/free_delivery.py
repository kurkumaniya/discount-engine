from decimal import Decimal

from ..context import DiscountContext
from .base import Discount, Stage, Target


class FreeDeliveryDiscount(Discount):
    stage = Stage.DELIVERY
    target = Target.DELIVERY

    def __init__(self, name: str, threshold: Decimal):
        super().__init__(name)
        self._threshold = threshold

    def _calculate(self, context: DiscountContext):
        if context.goods_total <= self._threshold:
            return None
        return context.delivery_cost, f"Сумма товаров {context.goods_total} больше {self._threshold}"
