# services/trading_service.py

from typing import Dict, Any, List, Optional
from loguru import logger
from infrastructure.bybit_client import BybitClient
from strategies.grid_strategy import GridStrategy
from modules.pair import PairConfig
from services.risk_manager import RiskManager

class TradingService:
    """Сервис для выполнения торговых операций"""
    
    def __init__(self, client: BybitClient, risk_manager: RiskManager):
        self.client = client
        self.risk_manager = risk_manager
        self.active_strategies: Dict[int, GridStrategy] = {}
    
    def start_strategy(self, pair_config: PairConfig, levels: List) -> bool:
        """Запускает стратегию для пары"""
        try:
            strategy = GridStrategy({
                'symbol': pair_config.symbol,
                'csv_file': pair_config.csv_filename,
                'balance': pair_config.max_buy_balance_usdt,
                'levels': levels
            })
            
            self.active_strategies[pair_config.id] = strategy
            logger.info(f"Стратегия запущена для {pair_config.symbol}")
            return True
        except Exception as e:
            logger.error(f"Ошибка запуска стратегии: {e}")
            return False
    
    def stop_strategy(self, pair_id: int) -> bool:
        """Останавливает стратегию"""
        if pair_id in self.active_strategies:
            del self.active_strategies[pair_id]
            logger.info(f"Стратегия остановлена для пары {pair_id}")
            return True
        return False
    
    def place_order(self, symbol: str, side: str, amount: float, price: float) -> Dict:
        """Выставляет ордер"""
        if not self.risk_manager.check_order_allowed(pair_config, amount):
            return {}
        
        order = self.client.place_limit_order(symbol, side, amount, price)
        return order
    
    def cancel_order(self, order_id: str, symbol: str) -> bool:
        """Отменяет ордер"""
        return self.client.cancel_order(order_id, symbol)
    
    def get_open_orders(self, symbol: str = None) -> List[Dict]:
        """Получает открытые ордера"""
        return self.client.get_open_orders(symbol)
    
    def update(self):
        """Обновляет состояние всех стратегий"""
        for pair_id, strategy in self.active_strategies.items():
            try:
                # Получаем текущую цену
                price = self.client.get_ticker(strategy.symbol).get('last', 0)
                if price > 0:
                    strategy.on_price_update(price)
            except Exception as e:
                logger.error(f"Ошибка обновления стратегии {pair_id}: {e}")