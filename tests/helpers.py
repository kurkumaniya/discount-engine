import unittest
from datetime import date
from decimal import Decimal

from discount_engine import (CartItem, Customer, DiscountFactory, Order, PricingEngine,
                             Product)

TODAY = date(2026, 12, 23)


def item(price, quantity=1, category="Разное"):
    return CartItem(Product(f"{category}-{price}", "Товар", price, category), quantity)


def order(*items, delivery="0", promo=None, last=None, first=False):
    return Order("o-1", Customer("c-1", last, first), items, TODAY, delivery, promo)


def percent(value=10, name="Распродажа"):
    return {"type": "percent", "value": value, "name": name}


def fixed(value=500, threshold=0, name="Фикс"):
    return {"type": "fixed", "value": value, "threshold": threshold, "name": name}


def promo(value=10, kind="percent", code="SALE", active=True, expires=None, name="Промокод"):
    config = {"type": "promo", "code": code, "kind": kind, "value": value,
              "active": active, "name": name}
    if expires:
        config["expiresAt"] = expires
    return config


BOOKS = {"type": "threeForTwo", "category": "Книги", "name": "3 по цене 2"}
LOYALTY = {"type": "loyalty", "percent": 5, "days": 30, "name": "Лояльность"}
FIRST = {"type": "firstOrder", "percent": 10, "name": "Первый заказ"}
DELIVERY = {"type": "freeDelivery", "threshold": 5000, "name": "Бесплатная доставка"}


class EngineTestCase(unittest.TestCase):
    def price(self, configs, cart):
        return PricingEngine(DiscountFactory.create_all(configs)).calculate(cart)

    def assertPricing(self, result, final, breakdown=()):
        """breakdown: пары (название, сумма) в порядке применения."""
        self.assertEqual(result.final_total, Decimal(final))
        self.assertEqual([(d.name, d.amount) for d in result.applied_discounts],
                         [(name, Decimal(amount)) for name, amount in breakdown])
        self.assertEqual(result.base_total - sum(d.amount for d in result.applied_discounts),
                         result.final_total)
        self.assertTrue(all(d.reason for d in result.applied_discounts))
