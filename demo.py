import json
from datetime import date

from discount_engine import (CartItem, Customer, DiscountFactory, Order, PricingEngine,
                             Product)

CONFIG = [
    {"type": "percent", "value": 10, "name": "Осенняя распродажа"},
    {"type": "fixed", "value": 500, "threshold": 3000, "name": "500 рублей от 3000"},
    {"type": "threeForTwo", "category": "Книги", "name": "3 по цене 2"},
    {"type": "loyalty", "percent": 5, "days": 30, "name": "Лояльность"},
    {"type": "firstOrder", "percent": 10, "name": "Первый заказ"},
    {"type": "promo", "code": "WINTER15", "kind": "percent", "value": 15,
     "expiresAt": "2026-12-31", "active": True, "name": "Зимний промокод"},
    {"type": "freeDelivery", "threshold": 5000, "name": "Бесплатная доставка"},
]


def main():
    order = Order(
        id="A-1001",
        customer=Customer("c-1", last_purchase_date=date(2026, 12, 11)),
        items=[
            CartItem(Product(1, "Роман", "1000", "Книги"), 3),
            CartItem(Product(2, "Настольная лампа", "6000", "Дом"), 1),
        ],
        created_at=date(2026, 12, 23),
        delivery_cost="300",
        promo_code="winter15",
    )
    result = PricingEngine(DiscountFactory.create_all(CONFIG)).calculate(order)
    print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
