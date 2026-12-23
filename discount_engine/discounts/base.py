"""Единый контракт стратегий скидок."""
from abc import ABC, abstractmethod
from decimal import Decimal
from enum import Enum, IntEnum

from ..context import DiscountContext
from ..models import AppliedDiscount
from ..money import round_money


class Stage(IntEnum):
    """Этапы расчёта; числовое значение задаёт порядок."""
    QUANTITY = 1
    PERCENT = 2
    FIXED = 3
    DELIVERY = 4


class Target(Enum):
    GOODS = "goods"
    DELIVERY = "delivery"


class Rivalry(IntEnum):
    """Взаимоисключающие стороны. При равной выгоде побеждает большее значение."""
    REGULAR = 1
    PROMO = 2


class Discount(ABC):
    stage: Stage
    target: Target = Target.GOODS
    rivalry: Rivalry | None = None

    def __init__(self, name: str):
        self._name = name

    @property
    def name(self) -> str:
        return self._name

    def apply(self, context: DiscountContext) -> AppliedDiscount | None:
        """Применяет скидку к контексту. None означает, что правило не сработало.

        Здесь же в одном месте выполняются округление и ограничение суммы.
        """
        outcome = self._calculate(context)
        if outcome is None:
            return None
        amount, reason = outcome
        available = context.goods_total if self.target is Target.GOODS else context.delivery_cost
        amount = min(round_money(amount), available)
        if amount <= 0:
            return None
        if self.target is Target.GOODS:
            context.goods_total -= amount
        else:
            context.delivery_cost -= amount
        applied = AppliedDiscount(self.name, amount, reason)
        context.applied_discounts.append(applied)
        self._after_apply(context)
        return applied

    @abstractmethod
    def _calculate(self, context: DiscountContext) -> tuple[Decimal, str] | None:
        """Возвращает (сумма, причина) или None, не изменяя контекст."""

    def _after_apply(self, context: DiscountContext) -> None:
        pass
