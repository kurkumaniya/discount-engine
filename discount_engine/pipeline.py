"""Chain of Responsibility: по одному обработчику на этап расчёта."""
from typing import Sequence

from .context import DiscountContext
from .discounts.base import Discount, Stage


class StageHandler:
    def __init__(self, stage: Stage, next_handler: "StageHandler | None" = None):
        self._stage = stage
        self._next = next_handler

    def handle(self, context: DiscountContext, discounts: Sequence[Discount]) -> None:
        current = [d for d in discounts if d.stage == self._stage]  # порядок конфигурации
        for discount in self._resolve_rivalry(context, current):
            discount.apply(context)
        if self._next:
            self._next.handle(context, discounts)

    @staticmethod
    def _resolve_rivalry(context, discounts):
        """Оставляет только более выгодную из взаимоисключающих сторон.

        Выгода каждой стороны считается пробным расчётом от одной и той же суммы.
        """
        benefits = {}
        for side in {d.rivalry for d in discounts if d.rivalry is not None}:
            trial = context.fork()
            applied = [d.apply(trial) for d in discounts if d.rivalry == side]
            benefits[side] = sum(a.amount for a in applied if a)
        if not benefits:
            return discounts
        winner = max(benefits, key=lambda side: (benefits[side], side))
        return [d for d in discounts if d.rivalry in (None, winner)]


def build_chain() -> StageHandler:
    handler = None
    for stage in sorted(Stage, reverse=True):
        handler = StageHandler(stage, handler)
    return handler
