# models/pair.py

from dataclasses import dataclass
from datetime import datetime
from typing import Optional
from enum import Enum

class PairStatus(str, Enum):
    ACTIVE = "active"
    PAUSED = "paused"
    STOPPED = "stopped"
    ERROR = "error"

@dataclass
class PairConfig:
    """Конфигурация торговой пары"""
    id: Optional[int] = None
    symbol: str = ""
    display_name: str = ""
    
    # Настройки точности
    price_precision: int = 2
    amount_precision: int = 5
    
    # Настройки поведения
    check_interval_sec: int = 5
    mode: str = "sync"
    cancel_on_start: bool = False
    
    # Настройки рисков
    max_open_orders: int = 30
    max_buy_balance_usdt: float = 1000.0
    min_balance_usdt: float = 50.0
    stop_loss_percent: Optional[float] = None
    
    # Статус
    status: str = PairStatus.STOPPED
    csv_filename: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    
    # Статистика
    total_bought_usdt: float = 0.0
    total_sold_usdt: float = 0.0
    current_pnl_usdt: float = 0.0
    current_pnl_percent: float = 0.0

@dataclass
class GridLevel:
    """Уровень сетки"""
    level_id: int
    buy_price: float
    buy_amount_usdt: float
    sell_price: float
    
    buy_order_id: Optional[str] = None
    sell_order_id: Optional[str] = None
    is_executed: bool = False
    executed_at: Optional[datetime] = None