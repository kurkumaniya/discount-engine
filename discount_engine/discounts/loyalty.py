from decimal import Decimal

from ..context import DiscountContext
from .base import Discount, Stage
from .percent import percent_of
from .three_for_two import _plural


class LoyaltyDiscount(Discount):
    stage = Stage.PERCENT

    def __init__(self, name: str, percent: Decimal, days: int):
        super().__init__(name)
        self._percent = percent
        self._days = days

    def _calculate(self, context: DiscountContext):
        last = context.order.customer.last_purchase_date
        if last is None:
            return None
        passed = (context.order.created_at - last).days
        if not 0 <= passed <= self._days:
            return None
        days = _plural(passed, "день", "дня", "дней")
        return (percent_of(context.goods_total, self._percent),
                f"Последняя покупка была {passed} {days} назад")
