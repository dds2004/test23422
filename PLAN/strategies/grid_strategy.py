# strategies/grid_strategy.py

from typing import List, Dict, Any, Optional
from loguru import logger
from strategies.base import BaseStrategy
from modules.pair import GridLevel
from utils.csv_parser import load_grid_levels

class GridStrategy(BaseStrategy):
    """Сеточная стратегия"""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.csv_file = config.get('csv_file', '')
        self.levels: List[GridLevel] = []
        self.open_positions = []
        self.balance = config.get('balance', 1000.0)
        self.coins = 0.0
        self.load_levels()
    
    def load_levels(self):
        """Загружает уровни из CSV"""
        if self.csv_file:
            self.levels = load_grid_levels(self.csv_file)
            logger.info(f"Загружено {len(self.levels)} уровней для {self.symbol}")
    
    def get_levels(self) -> List[GridLevel]:
        return self.levels
    
    def on_price_update(self, price: float):
        """Обновляет состояние при изменении цены"""
        # Здесь логика проверки уровней и выставления ордеров
        pass
    
    def on_order_filled(self, order: Dict):
        """Обработка исполнения ордера"""
        side = order.get('side', '').lower()
        price = order.get('price', 0)
        amount = order.get('amount', 0)
        
        if side == 'buy':
            self.coins += amount
            self.balance -= price * amount
            logger.info(f"Покупка: {amount} монет по {price}")
        elif side == 'sell':
            self.coins -= amount
            self.balance += price * amount
            logger.info(f"Продажа: {amount} монет по {price}")
    
    def on_order_cancelled(self, order: Dict):
        logger.info(f"Ордер отменен: {order.get('id')}")
    
    def sync(self):
        """Синхронизация состояния"""
        # Здесь логика синхронизации ордеров с биржей
        pass
    
    def get_position_value(self, current_price: float) -> float:
        """Получает стоимость позиции"""
        return self.balance + self.coins * current_price
    
    def get_pnl(self, current_price: float, initial_balance: float) -> float:
        """Получает PnL"""
        current_value = self.get_position_value(current_price)
        return current_value - initial_balance