from datetime import timedelta

from .helpers import (BOOKS, DELIVERY, FIRST, LOYALTY, TODAY, EngineTestCase, fixed, item,
                      order, percent, promo)


class PercentTests(EngineTestCase):
    def test_applies_to_goods_only(self):
        result = self.price([percent()], order(item(1000), delivery=300))
        self.assertPricing(result, "1200", [("Распродажа", "100")])

    def test_empty_cart_not_applied(self):
        self.assertPricing(self.price([percent()], order()), "0")

    def test_same_stage_is_sequential_in_config_order(self):
        result = self.price([percent(10, "A"), percent(50, "B")], order(item(1000)))
        self.assertPricing(result, "450", [("A", "100"), ("B", "450")])


class FixedTests(EngineTestCase):
    def test_threshold_is_inclusive(self):
        result = self.price([fixed(500, 3000)], order(item(3000)))
        self.assertPricing(result, "2500", [("Фикс", "500")])

    def test_below_threshold(self):
        self.assertPricing(self.price([fixed(500, 3000)], order(item("2999.99"))), "2999.99")

    def test_never_below_zero(self):
        result = self.price([fixed(10_000)], order(item(100), delivery=50))
        self.assertPricing(result, "50", [("Фикс", "100")])


class ThreeForTwoTests(EngineTestCase):
    def test_three_units(self):
        result = self.price([BOOKS], order(item(1000, 3, "Книги")))
        self.assertPricing(result, "2000", [("3 по цене 2", "1000")])
        self.assertEqual(result.applied_discounts[0].reason,
                         "Категория Книги: 3 единицы, 1 бесплатно")

    def test_two_units_and_other_category(self):
        cart = order(item(100, 2, "Книги"), item(100, 1, "Дом"))
        self.assertPricing(self.price([BOOKS], cart), "300")

    def test_cheapest_in_each_triple_is_free(self):
        cart = order(*(item(p, 1, "Книги") for p in (20, 100, 80, 10, 90, 30)))
        # тройки (100, 90, 80) и (30, 20, 10)
        self.assertPricing(self.price([BOOKS], cart), "240", [("3 по цене 2", "90")])

    def test_quantity_spanning_several_triples(self):
        cart = order(item(100, 4, "Книги"), item(50, 3, "Книги"))
        # (100,100,100) (100,50,50); неполная тройка (50)
        self.assertPricing(self.price([BOOKS], cart), "400", [("3 по цене 2", "150")])

    def test_duplicate_rule_does_not_apply_twice(self):
        result = self.price([BOOKS, BOOKS], order(item(100, 3, "Книги")))
        self.assertPricing(result, "200", [("3 по цене 2", "100")])


class PromoTests(EngineTestCase):
    def test_percent_and_fixed(self):
        for kind, amount in (("percent", "100"), ("fixed", "10")):
            with self.subTest(kind):
                result = self.price([promo(10, kind)], order(item(1000), promo="SALE"))
                self.assertPricing(result, str(1000 - int(amount)), [("Промокод", amount)])

    def test_case_and_spaces_are_ignored(self):
        result = self.price([promo()], order(item(1000), promo="  sale "))
        self.assertPricing(result, "900", [("Промокод", "100")])

    def test_expiry_date_is_inclusive(self):
        result = self.price([promo(expires=TODAY.isoformat())], order(item(1000), promo="SALE"))
        self.assertPricing(result, "900", [("Промокод", "100")])

    def test_not_applied(self):
        yesterday = (TODAY - timedelta(days=1)).isoformat()
        cases = {
            "просрочен": (promo(expires=yesterday), "SALE"),
            "неизвестен": (promo(), "NOPE"),
            "выключен": (promo(active=False), "SALE"),
            "не введён": (promo(), None),
        }
        for label, (config, code) in cases.items():
            with self.subTest(label):
                self.assertPricing(self.price([config], order(item(1000), promo=code)), "1000")


class LoyaltyTests(EngineTestCase):
    def test_exactly_30_days(self):
        cart = order(item(1000), last=TODAY - timedelta(days=30))
        self.assertPricing(self.price([LOYALTY], cart), "950", [("Лояльность", "50")])

    def test_today_counts(self):
        result = self.price([LOYALTY], order(item(1000), last=TODAY))
        self.assertPricing(result, "950", [("Лояльность", "50")])

    def test_not_applied(self):
        for last in (None, TODAY - timedelta(days=31), TODAY + timedelta(days=1)):
            with self.subTest(last=last):
                self.assertPricing(self.price([LOYALTY], order(item(1000), last=last)), "1000")


class FirstOrderTests(EngineTestCase):
    def test_applied(self):
        result = self.price([FIRST], order(item(1000), first=True))
        self.assertPricing(result, "900", [("Первый заказ", "100")])

    def test_not_applied(self):
        self.assertPricing(self.price([FIRST], order(item(1000))), "1000")


class FreeDeliveryTests(EngineTestCase):
    def test_above_threshold(self):
        result = self.price([DELIVERY], order(item("5000.01"), delivery=300))
        self.assertPricing(result, "5000.01", [("Бесплатная доставка", "300")])

    def test_threshold_is_strict(self):
        self.assertPricing(self.price([DELIVERY], order(item(5000), delivery=300)), "5300")

    def test_free_delivery_already_adds_no_record(self):
        self.assertPricing(self.price([DELIVERY], order(item(6000))), "6000")


class RoundingTests(EngineTestCase):
    def test_half_to_even(self):
        for price, discount in (("0.25", "0.02"), ("0.35", "0.04")):
            with self.subTest(price=price):
                result = self.price([percent()], order(item(price)))
                self.assertEqual(result.applied_discounts[0].amount.as_tuple().exponent, -2)
                self.assertEqual(str(result.applied_discounts[0].amount), discount)

    def test_amount_rounded_to_zero_is_skipped(self):
        self.assertPricing(self.price([percent()], order(item("0.04"))), "0.04")
