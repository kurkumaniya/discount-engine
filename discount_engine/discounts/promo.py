from abc import abstractmethod
from datetime import date
from decimal import Decimal

from ..context import DiscountContext, normalize_code
from .base import Discount, Rivalry, Stage
from .percent import percent_of


class PromoCodeDiscount(Discount):
    """Общая проверка кода; формула задаётся подклассом."""

    def __init__(self, name: str, code: str, value: Decimal,
                 expires_at: date | None = None, active: bool = True):
        super().__init__(name)
        self.code = normalize_code(code)
        self.active = active
        self._value = value
        self._expires_at = expires_at

    def _calculate(self, context: DiscountContext):
        if (
            not self.active
            or normalize_code(context.entered_promo_code) != self.code
            or context.applied_promo_code is not None
            or (self._expires_at is not None and context.order.created_at > self._expires_at)
        ):
            return None
        amount, description = self._benefit(context)
        return amount, f"Промокод {context.entered_promo_code.strip()}: {description}"

    def _after_apply(self, context: DiscountContext) -> None:
        context.applied_promo_code = self.code

    @abstractmethod
    def _benefit(self, context: DiscountContext) -> tuple[Decimal, str]:
        ...


class PercentPromoDiscount(PromoCodeDiscount):
    stage = Stage.PERCENT
    rivalry = Rivalry.PROMO

    def _benefit(self, context):
        return percent_of(context.goods_total, self._value), f"{self._value}% от суммы товаров"


class FixedPromoDiscount(PromoCodeDiscount):
    stage = Stage.FIXED

    def _benefit(self, context):
        return self._value, f"скидка {self._value} руб."
