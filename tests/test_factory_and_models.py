import json
from decimal import Decimal

from discount_engine import (CartItem, ConfigError, DiscountFactory, DiscountRegistry,
                             Product, ValidationError)
from discount_engine.discounts import Discount, PercentDiscount, Stage

from .helpers import EngineTestCase, fixed, item, order, percent, promo


class FactoryTests(EngineTestCase):
    def test_create(self):
        self.assertIsInstance(DiscountFactory.create("percent", percent()), PercentDiscount)

    def test_json_string(self):
        result = self.price(json.dumps([percent(12.5)]), order(item(200)))
        self.assertPricing(result, "175", [("Распродажа", "25")])

    def test_invalid_configuration(self):
        cases = [
            [{"type": "unknown"}], [{"name": "без type"}], [{"type": "percent", "name": "x"}],
            [percent(101)], [percent(-1)], [percent("abc")], [percent("NaN")],
            [{**fixed(), "treshold": 1}], [promo(kind="other")], [promo(expires="31.12.2026")],
            [promo(), promo(code="sale")], "not json", {"type": "percent"},
        ]
        for config in cases:
            with self.subTest(config=config), self.assertRaises(ConfigError):
                DiscountFactory.create_all(config)

    def test_registry_is_singleton(self):
        self.assertIs(DiscountRegistry(), DiscountRegistry())

    def test_new_type_needs_no_engine_change(self):
        class OneRouble(Discount):
            stage = Stage.FIXED

            def _calculate(self, context):
                return Decimal("1"), "тест расширения"

        registry = DiscountRegistry()
        registry.register("oneRouble", lambda c: OneRouble(c["name"]))
        self.addCleanup(registry.unregister, "oneRouble")
        result = self.price([{"type": "oneRouble", "name": "Новинка"}], order(item(10)))
        self.assertPricing(result, "9", [("Новинка", "1")])


class ValidationTests(EngineTestCase):
    def test_invalid_input(self):
        product = Product(1, "Товар", 10, "Разное")
        cases = [
            lambda: CartItem(product, 0),
            lambda: CartItem(product, 1.5),
            lambda: Product(1, "Товар", -1, "Разное"),
            lambda: Product(1, "Товар", "Infinity", "Разное"),
            lambda: order(delivery=-1),
        ]
        for index, make in enumerate(cases):
            with self.subTest(index), self.assertRaises(ValidationError):
                make()
