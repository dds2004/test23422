# core/constants.py

# Статусы
class BotStatus:
    STOPPED = "stopped"
    RUNNING = "running"
    PAUSED = "paused"
    ERROR = "error"

class OrderStatus:
    OPEN = "open"
    CLOSED = "closed"
    CANCELLED = "cancelled"
    PARTIAL = "partial"

# Типы ордеров
class OrderSide:
    BUY = "buy"
    SELL = "sell"

class OrderType:
    LIMIT = "limit"
    MARKET = "market"

# Интервалы для данных
INTERVALS = {
    '1m': 60,
    '5m': 300,
    '15m': 900,
    '30m': 1800,
    '1h': 3600,
    '4h': 14400,
    '1d': 86400,
}

# Максимальные лимиты
MAX_ORDERS_PER_PAIR = 100
MAX_PAIRS = 50