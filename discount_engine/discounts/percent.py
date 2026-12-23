from decimal import Decimal

from ..context import DiscountContext
from .base import Discount, Rivalry, Stage


def percent_of(amount: Decimal, percent: Decimal) -> Decimal:
    return amount * percent / 100


class PercentDiscount(Discount):
    stage = Stage.PERCENT
    rivalry = Rivalry.REGULAR

    def __init__(self, name: str, percent: Decimal):
        super().__init__(name)
        self._percent = percent

    def _calculate(self, context: DiscountContext):
        return percent_of(context.goods_total, self._percent), f"{self._percent}% от суммы товаров"
