from decimal import Decimal

from ..context import DiscountContext
from .base import Discount, Stage
from .percent import percent_of


class FirstOrderDiscount(Discount):
    stage = Stage.PERCENT

    def __init__(self, name: str, percent: Decimal):
        super().__init__(name)
        self._percent = percent

    def _calculate(self, context: DiscountContext):
        if not context.order.customer.is_first_order:
            return None
        return percent_of(context.goods_total, self._percent), f"Первый заказ: {self._percent}%"
