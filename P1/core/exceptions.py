# core/exceptions.py

class BotException(Exception):
    """Базовое исключение бота"""
    pass

class ApiException(BotException):
    """Ошибка API"""
    pass

class OrderException(BotException):
    """Ошибка при работе с ордерами"""
    pass

class StrategyException(BotException):
    """Ошибка стратегии"""
    pass

class ConfigException(BotException):
    """Ошибка конфигурации"""
    pass