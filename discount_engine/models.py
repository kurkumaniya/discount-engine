"""Неизменяемые модели предметной области."""
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal

from .errors import ValidationError
from .money import round_money, to_decimal


def _text(value, field: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{field}: ожидается непустая строка")


def _as_date(value, field: str) -> date:
    if isinstance(value, datetime):
        return value.date()
    if not isinstance(value, date):
        raise ValidationError(f"{field}: ожидается дата")
    return value


@dataclass(frozen=True)
class Product:
    id: str | int
    name: str
    base_price: Decimal
    category: str

    def __post_init__(self):
        _text(self.name, "Product.name")
        _text(self.category, "Product.category")
        object.__setattr__(self, "base_price", to_decimal(self.base_price, "Product.base_price"))


@dataclass(frozen=True)
class CartItem:
    product: Product
    quantity: int

    def __post_init__(self):
        if type(self.quantity) is not int or self.quantity <= 0:
            raise ValidationError(f"CartItem.quantity: целое число больше 0, получено {self.quantity!r}")

    @property
    def total(self) -> Decimal:
        return round_money(self.product.base_price * self.quantity)


@dataclass(frozen=True)
class Customer:
    id: str
    last_purchase_date: date | None = None
    is_first_order: bool = False

    def __post_init__(self):
        _text(self.id, "Customer.id")
        if self.last_purchase_date is not None:
            value = _as_date(self.last_purchase_date, "Customer.last_purchase_date")
            object.__setattr__(self, "last_purchase_date", value)
        if not isinstance(self.is_first_order, bool):
            raise ValidationError("Customer.is_first_order: ожидается bool")


@dataclass(frozen=True)
class Order:
    id: str
    customer: Customer
    items: tuple[CartItem, ...]
    created_at: date
    delivery_cost: Decimal
    promo_code: str | None = None

    def __post_init__(self):
        _text(self.id, "Order.id")
        object.__setattr__(self, "items", tuple(self.items))
        object.__setattr__(self, "created_at", _as_date(self.created_at, "Order.created_at"))
        cost = round_money(to_decimal(self.delivery_cost, "Order.delivery_cost"))
        object.__setattr__(self, "delivery_cost", cost)
        if self.promo_code is not None and not isinstance(self.promo_code, str):
            raise ValidationError("Order.promo_code: ожидается строка или None")


@dataclass(frozen=True)
class AppliedDiscount:
    name: str
    amount: Decimal
    reason: str


@dataclass(frozen=True)
class PricingResult:
    base_total: Decimal
    applied_discounts: tuple[AppliedDiscount, ...]
    final_total: Decimal

    def to_dict(self) -> dict:
        return {
            "baseTotal": str(self.base_total),
            "appliedDiscounts": [
                {"name": d.name, "amount": str(d.amount), "reason": d.reason}
                for d in self.applied_discounts
            ],
            "finalTotal": str(self.final_total),
        }
