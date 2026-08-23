# models/pair.py
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
from enum import Enum

class PairStatus(str, Enum):
    ACTIVE = "active"
    PAUSED = "paused"
    STOPPED = "stopped"
    ERROR = "error"

class LevelStatus(str, Enum):
    IDLE = "idle"                # нет ордеров, уровень не исполнен
    BUY_PENDING = "buy_pending"  # BUY ордер выставлен, ждём исполнения
    BOUGHT = "bought"            # куплено, но SELL ещё не выставлен (или ждём цену)
    SELL_PENDING = "sell_pending"  # SELL ордер выставлен, ждём продажи
    SOLD = "sold"                # продано, уровень снова IDLE (но можно не использовать)

@dataclass
class PairConfig:
    id: Optional[int] = None
    symbol: str = ""
    display_name: str = ""
    exchange: str = "bybit"
    price_precision: int = 2
    amount_precision: int = 5
    check_interval_sec: int = 5
    mode: str = "sync"
    cancel_on_start: bool = False
    max_open_orders: int = 30
    max_buy_balance_usdt: float = 1000.0
    min_balance_usdt: float = 50.0
    stop_loss_percent: Optional[float] = None
    status: str = PairStatus.STOPPED
    csv_filename: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    total_bought_usdt: float = 0.0
    total_sold_usdt: float = 0.0
    current_pnl_usdt: float = 0.0
    current_pnl_percent: float = 0.0

@dataclass
class GridLevel:
    level_id: int
    buy_price: float
    buy_amount_usdt: float
    sell_price: float
    # Динамические поля
    bought_coins: float = 0.0                # количество монет, купленных на этом уровне
    buy_order_id: Optional[str] = None       # ID BUY ордера на бирже
    sell_order_id: Optional[str] = None      # ID SELL ордера на бирже
    status: str = LevelStatus.IDLE           # текущий статус уровня
    is_executed: bool = False                # для обратной совместимости (можно потом удалить)
    executed_at: Optional[datetime] = None