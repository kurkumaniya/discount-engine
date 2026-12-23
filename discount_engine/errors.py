class ValidationError(ValueError):
    """Некорректные входные данные заказа."""


class ConfigError(ValueError):
    """Некорректная конфигурация скидки."""
