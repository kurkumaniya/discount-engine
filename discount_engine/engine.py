from typing import Iterable

from .context import DiscountContext
from .discounts.base import Discount
from .models import Order, PricingResult
from .pipeline import build_chain


class PricingEngine:
    """Управляет процессом расчёта. Знает только абстракцию Discount."""

    def __init__(self, discounts: Iterable[Discount]):
        self._discounts = tuple(discounts)
        self._chain = build_chain()

    def calculate(self, order: Order) -> PricingResult:
        context = DiscountContext(order)
        base_total = context.goods_total + context.delivery_cost
        self._chain.handle(context, self._discounts)
        return PricingResult(
            base_total=base_total,
            applied_discounts=tuple(context.applied_discounts),
            final_total=context.goods_total + context.delivery_cost,
        )
