"""Decorator: логирование вызова стратегии без изменения её класса."""
import logging

from ..context import DiscountContext
from .base import Discount

logger = logging.getLogger("discount_engine")


class LoggingDiscount(Discount):
    def __init__(self, inner: Discount):
        super().__init__(inner.name)
        self._inner = inner
        self.stage = inner.stage
        self.target = inner.target
        self.rivalry = inner.rivalry

    def apply(self, context: DiscountContext):
        result = self._inner.apply(context)
        logger.info("%s%s: заказ %s, %s",
                    "[проба] " if context.is_simulation else "", self.name, context.order.id,
                    f"скидка {result.amount}" if result else "не применена")
        return result

    def _calculate(self, context: DiscountContext):
        return self._inner._calculate(context)
