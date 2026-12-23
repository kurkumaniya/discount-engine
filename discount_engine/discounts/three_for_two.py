from ..context import DiscountContext
from ..money import ZERO, round_money
from .base import Discount, Stage


def _plural(n: int, one: str, few: str, many: str) -> str:
    if n % 10 == 1 and n % 100 != 11:
        return one
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return few
    return many


class ThreeForTwoDiscount(Discount):
    """Единицы категории сортируются по убыванию цены и делятся на тройки;
    в каждой полной тройке бесплатна самая дешёвая."""
    stage = Stage.QUANTITY

    def __init__(self, name: str, category: str):
        super().__init__(name)
        self._category = category

    def _calculate(self, context: DiscountContext):
        if self._category in context.discounted_categories:
            return None
        items = sorted(
            (i for i in context.order.items if i.product.category == self._category),
            key=lambda i: i.product.base_price,
            reverse=True,
        )
        position, amount = 0, ZERO
        for item in items:
            end = position + item.quantity
            # сколько «третьих» позиций попало в этот отрезок
            amount += round_money(item.product.base_price * (end // 3 - position // 3))
            position = end
        free = position // 3
        if not free:
            return None
        units = _plural(position, "единица", "единицы", "единиц")
        return amount, f"Категория {self._category}: {position} {units}, {free} бесплатно"

    def _after_apply(self, context: DiscountContext) -> None:
        context.discounted_categories.add(self._category)
