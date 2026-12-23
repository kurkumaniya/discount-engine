"""Синглтон-реестр фабричных создателей. Данные заказов здесь не хранятся."""
from threading import Lock
from typing import Callable, Mapping

from .discounts.base import Discount
from .errors import ConfigError

Creator = Callable[[Mapping], Discount]


class DiscountRegistry:
    _instance = None
    _lock = Lock()

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                instance = super().__new__(cls)
                instance._creators = {}
                cls._instance = instance
        return cls._instance

    def register(self, type_name: str, creator: Creator) -> None:
        if type_name in self._creators:
            raise ConfigError(f"Тип скидки {type_name!r} уже зарегистрирован")
        self._creators[type_name] = creator

    def unregister(self, type_name: str) -> None:
        self._creators.pop(type_name, None)

    def get(self, type_name: str) -> Creator:
        try:
            return self._creators[type_name]
        except (KeyError, TypeError):
            raise ConfigError(f"Неизвестный тип скидки: {type_name!r}") from None
