# Движок скидок маркетплейса «Штучки-Дрючки»

Расширяемый расчёт скидок с подробным breakdown. Python 3.10+, без сторонних зависимостей.

## Запуск

```bash
python demo.py                  # демонстрационный пример
python -m unittest -v           # тесты
```

## Схема классов

```mermaid
classDiagram
    PricingEngine --> StageHandler
    PricingEngine ..> DiscountContext : создаёт на каждый расчёт
    PricingEngine ..> PricingResult
    StageHandler --> StageHandler : next
    StageHandler ..> Discount : apply(context)
    DiscountFactory ..> DiscountRegistry
    DiscountFactory ..> Discount : создаёт
    Discount <|-- PercentDiscount
    Discount <|-- FixedDiscount
    Discount <|-- ThreeForTwoDiscount
    Discount <|-- LoyaltyDiscount
    Discount <|-- FirstOrderDiscount
    Discount <|-- FreeDeliveryDiscount
    Discount <|-- PromoCodeDiscount
    PromoCodeDiscount <|-- PercentPromoDiscount
    PromoCodeDiscount <|-- FixedPromoDiscount
    Discount <|-- LoggingDiscount
    LoggingDiscount o-- Discount
```

## Паттерны

| Паттерн | Где |
|---|---|
| Стратегия | `discount_engine/discounts/` |
| Фабрика | `DiscountFactory.create(type, config)` |
| Синглтон | `DiscountRegistry` хранит только создателей, без данных заказов |
| Chain of Responsibility | `StageHandler` в `pipeline.py` |
| Decorator | `LoggingDiscount` |

Движок не проверяет конкретные классы и значения `type`: стратегия сама объявляет
этап (`stage`), цель (`target`) и сторону конфликта (`rivalry`).

## Порядок скидок

1. «3 по цене 2».
2. Процентные: обычные или процентный промокод, лояльность, первый заказ.
3. Фиксированные, включая фиксированный промокод.
4. Бесплатная доставка.

Внутри этапа сохраняется порядок конфигурации, каждая скидка считается от уже
уменьшенной суммы.

## Промокоды

- Регистр и пробелы по краям не учитываются: `" winter15 "` равно `WINTER15`.
- Дата окончания включительна.
- Неизвестный, просроченный или выключенный код не меняет цену.
- Код применяется не более одного раза за расчёт; два активных правила с одним кодом
  считаются ошибкой конфигурации.
- Процентный промокод не суммируется с обычными процентными скидками. Обе стороны
  пробно считаются от одной суммы (на начало процентного этапа), выбирается большая
  выгода, при равенстве — промокод. Несколько обычных процентных скидок сравниваются
  с промокодом вместе.

## Трактовка «3 по цене 2»

Единицы категории сортируются по убыванию цены и делятся на тройки, в каждой полной
тройке бесплатна самая дешёвая. Для цен 100, 90, 80, 30, 20, 10 бесплатны 80 и 10.
Второе правило на ту же категорию не применяется.

## Округление

Только `Decimal`, банковское округление (half to even) до копеек. Округляются:
стоимость каждой позиции (цена × количество), исходная доставка и сумма каждой скидки
в момент её расчёта (в «3 по цене 2» — по позициям). Итоги складываются из уже
округлённых значений.

## Некорректный ввод

- Заказ: отрицательные или нечисловые деньги, `quantity` не целое или не больше 0 —
  `ValidationError`.
- Конфигурация: неизвестный тип или поле, пропущенное поле, процент больше 100,
  неверная дата — `ConfigError`.
- Пустая корзина допустима, доставка при этом оплачивается.
- Скидка не превышает соответствующую часть заказа; нулевые скидки в breakdown не
  попадают.

## Конфигурация

Список словарей или JSON-строка.

| type | Поля |
|---|---|
| `percent` | `name`, `value` |
| `fixed` | `name`, `value`, `threshold` |
| `threeForTwo` | `name`, `category` |
| `loyalty` | `name`, `percent`, `days` |
| `firstOrder` | `name`, `percent` |
| `freeDelivery` | `name`, `threshold` |
| `promo` | `name`, `code`, `kind` (`percent`/`fixed`), `value`, `active`, `expiresAt` (необязательно) |

## Как добавить скидку

Создать наследника `Discount` с `stage` и `_calculate()`, затем зарегистрировать:

```python
DiscountRegistry().register("myType", lambda config: MyDiscount(config["name"]))
```

Ядро менять не нужно.

## Имена полей

В коде используется стиль Python (`base_price`, `is_first_order`, `delivery_cost`),
в выводе `PricingResult.to_dict()` — имена из задания (`baseTotal`, `appliedDiscounts`,
`finalTotal`). Денежные значения выводятся строками, чтобы не терять точность.
