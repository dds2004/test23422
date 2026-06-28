# strategies/base.py

from abc import ABC, abstractmethod
from typing import Dict, Any, List
from modules.pair import GridLevel

class BaseStrategy(ABC):
    """Базовый класс для всех стратегий"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.name = config.get('name', 'BaseStrategy')
        self.symbol = config.get('symbol', '')
    
    @abstractmethod
    def get_levels(self) -> List[GridLevel]:
        """Получает уровни для торговли"""
        pass
    
    @abstractmethod
    def on_price_update(self, price: float):
        """Вызывается при обновлении цены"""
        pass
    
    @abstractmethod
    def on_order_filled(self, order: Dict):
        """Вызывается при исполнении ордера"""
        pass
    
    @abstractmethod
    def on_order_cancelled(self, order: Dict):
        """Вызывается при отмене ордера"""
        pass
    
    @abstractmethod
    def sync(self):
        """Синхронизация состояния"""
        pass