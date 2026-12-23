from datetime import timedelta

from discount_engine import DiscountFactory, PricingEngine
from discount_engine.discounts import LoggingDiscount

from .helpers import (BOOKS, DELIVERY, FIRST, LOYALTY, TODAY, EngineTestCase, fixed, item,
                      order, percent, promo)


class CombinationTests(EngineTestCase):
    def test_quantity_goes_before_percent(self):
        result = self.price([percent(), BOOKS], order(item(100, 3, "Книги")))
        self.assertPricing(result, "180", [("3 по цене 2", "100"), ("Распродажа", "20")])

    def test_better_side_wins(self):
        for promo_value, expected in ((15, "Промокод"), (5, "Распродажа")):
            with self.subTest(promo_value):
                result = self.price([percent(10), promo(promo_value)],
                                    order(item(1000), promo="SALE"))
                self.assertEqual([d.name for d in result.applied_discounts], [expected])

    def test_tie_goes_to_promo(self):
        result = self.price([percent(10), promo(10)], order(item(1000), promo="SALE"))
        self.assertPricing(result, "900", [("Промокод", "100")])

    def test_promo_competes_with_all_regular_percents_together(self):
        configs = [percent(10, "A"), percent(10, "B"), promo(15)]
        result = self.price(configs, order(item(1000), promo="SALE"))
        self.assertPricing(result, "810", [("A", "100"), ("B", "90")])

    def test_fixed_promo_stacks_with_percent(self):
        configs = [promo(100, "fixed"), percent()]
        result = self.price(configs, order(item(1000), promo="SALE"))
        self.assertPricing(result, "800", [("Распродажа", "100"), ("Промокод", "100")])

    def test_fixed_threshold_checked_after_percent(self):
        result = self.price([fixed(500, 3000), percent()], order(item(3100)))
        self.assertPricing(result, "2790", [("Распродажа", "310")])

    def test_delivery_checked_after_all_goods_discounts(self):
        result = self.price([DELIVERY, percent()], order(item(5500), delivery=300))
        self.assertPricing(result, "5250", [("Распродажа", "550")])

    def test_example_from_assignment(self):
        cart = order(item(1000, 3, "Книги"), item(2000), last=TODAY - timedelta(days=12))
        result = self.price([BOOKS, LOYALTY], cart)
        self.assertPricing(result, "3800", [("3 по цене 2", "1000"), ("Лояльность", "200")])
        self.assertEqual(result.to_dict()["baseTotal"], "5000.00")
        self.assertEqual(result.applied_discounts[1].reason,
                         "Последняя покупка была 12 дней назад")

    def test_all_compatible_discounts(self):
        configs = [DELIVERY, fixed(500, 3000), percent(), BOOKS, LOYALTY, FIRST,
                   promo(100, "fixed")]
        cart = order(item(1000, 3, "Книги"), item(6000), delivery=300, promo="SALE",
                     last=TODAY, first=True)
        self.assertPricing(self.price(configs, cart), "5556", [
            ("3 по цене 2", "1000"), ("Распродажа", "800"), ("Лояльность", "360"),
            ("Первый заказ", "684"), ("Фикс", "500"), ("Промокод", "100"),
            ("Бесплатная доставка", "300"),
        ])

    def test_empty_cart_keeps_delivery(self):
        result = self.price([percent(), fixed(), DELIVERY], order(delivery=300))
        self.assertPricing(result, "300")

    def test_engine_has_no_state_between_orders(self):
        engine = PricingEngine(DiscountFactory.create_all([BOOKS, promo()]))
        cart = order(item(100, 3, "Книги"), promo="SALE")
        self.assertEqual(engine.calculate(cart), engine.calculate(cart))

    def test_logging_decorator_keeps_result(self):
        plain = DiscountFactory.create_all([percent(), promo(20)])
        cart = order(item(1000), promo="SALE")
        with self.assertLogs("discount_engine", "INFO") as logs:
            decorated = PricingEngine(map(LoggingDiscount, plain)).calculate(cart)
        self.assertEqual(decorated, PricingEngine(plain).calculate(cart))
        self.assertTrue(any("[проба]" in line for line in logs.output))
