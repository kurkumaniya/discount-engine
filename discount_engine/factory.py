"""Фабрика: превращает описания из конфигурации в стратегии."""
import json
from datetime import date
from decimal import Decimal
from typing import Iterable, Mapping

from .discounts import (
    Discount, FirstOrderDiscount, FixedDiscount, FixedPromoDiscount, FreeDeliveryDiscount,
    LoyaltyDiscount, PercentDiscount, PercentPromoDiscount, PromoCodeDiscount,
    ThreeForTwoDiscount,
)
from .errors import ConfigError, ValidationError
from .money import to_decimal
from .registry import DiscountRegistry


def _check_keys(config: Mapping, required: set, optional: set = frozenset()) -> None:
    keys = set(config) - {"type"}
    missing, unknown = required - keys, keys - required - optional
    if missing:
        raise ConfigError(f"Не хватает полей: {', '.join(sorted(missing))}")
    if unknown:
        raise ConfigError(f"Неизвестные поля: {', '.join(sorted(map(str, unknown)))}")


def _number(config: Mapping, key: str) -> Decimal:
    try:
        return to_decimal(config[key], key)
    except ValidationError as error:
        raise ConfigError(str(error)) from None


def _percent(config: Mapping, key: str) -> Decimal:
    value = _number(config, key)
    if value > 100:
        raise ConfigError(f"{key}: процент не может быть больше 100")
    return value


def _string(config: Mapping, key: str) -> str:
    value = config[key]
    if not isinstance(value, str) or not value.strip():
        raise ConfigError(f"{key}: ожидается непустая строка")
    return value


def _percent_discount(c):
    _check_keys(c, {"name", "value"})
    return PercentDiscount(_string(c, "name"), _percent(c, "value"))


def _fixed_discount(c):
    _check_keys(c, {"name", "value", "threshold"})
    return FixedDiscount(_string(c, "name"), _number(c, "value"), _number(c, "threshold"))


def _three_for_two(c):
    _check_keys(c, {"name", "category"})
    return ThreeForTwoDiscount(_string(c, "name"), _string(c, "category"))


def _loyalty(c):
    _check_keys(c, {"name", "percent", "days"})
    if type(c["days"]) is not int or c["days"] < 0:
        raise ConfigError("days: ожидается целое неотрицательное число")
    return LoyaltyDiscount(_string(c, "name"), _percent(c, "percent"), c["days"])


def _first_order(c):
    _check_keys(c, {"name", "percent"})
    return FirstOrderDiscount(_string(c, "name"), _percent(c, "percent"))


def _free_delivery(c):
    _check_keys(c, {"name", "threshold"})
    return FreeDeliveryDiscount(_string(c, "name"), _number(c, "threshold"))


def _promo(c):
    _check_keys(c, {"name", "code", "kind", "value", "active"}, {"expiresAt"})
    kinds = {"percent": (PercentPromoDiscount, _percent), "fixed": (FixedPromoDiscount, _number)}
    if c["kind"] not in ("percent", "fixed"):
        raise ConfigError("kind: ожидается 'percent' или 'fixed'")
    if not isinstance(c["active"], bool):
        raise ConfigError("active: ожидается bool")
    expires = c.get("expiresAt")
    if isinstance(expires, str):
        try:
            expires = date.fromisoformat(expires)
        except ValueError:
            raise ConfigError("expiresAt: ожидается дата YYYY-MM-DD") from None
    if expires is not None and type(expires) is not date:
        raise ConfigError("expiresAt: ожидается дата YYYY-MM-DD")
    cls, parse = kinds[c["kind"]]
    return cls(_string(c, "name"), _string(c, "code"), parse(c, "value"), expires, c["active"])


_BUILT_IN = {
    "percent": _percent_discount,
    "fixed": _fixed_discount,
    "threeForTwo": _three_for_two,
    "loyalty": _loyalty,
    "firstOrder": _first_order,
    "freeDelivery": _free_delivery,
    "promo": _promo,
}

for _type, _creator in _BUILT_IN.items():
    DiscountRegistry().register(_type, _creator)


class DiscountFactory:
    @staticmethod
    def create(type_name: str, config: Mapping) -> Discount:
        return DiscountRegistry().get(type_name)(config)

    @classmethod
    def create_all(cls, configs: str | Iterable[Mapping]) -> list[Discount]:
        """Принимает список словарей или JSON-строку."""
        if isinstance(configs, str):
            try:
                configs = json.loads(configs, parse_float=Decimal)
            except json.JSONDecodeError as error:
                raise ConfigError(f"Некорректный JSON: {error}") from None
        if not isinstance(configs, (list, tuple)):
            raise ConfigError("Конфигурация должна быть списком")
        discounts, codes = [], set()
        for config in configs:
            if not isinstance(config, Mapping) or "type" not in config:
                raise ConfigError("Каждая запись должна быть объектом с полем type")
            discount = cls.create(config["type"], config)
            if isinstance(discount, PromoCodeDiscount) and discount.active:
                if discount.code in codes:
                    raise ConfigError(f"Промокод {discount.code!r} описан дважды")
                codes.add(discount.code)
            discounts.append(discount)
        return discounts
