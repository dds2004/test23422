# services/order_sync_service.py

from typing import List, Dict, Any, Optional
from loguru import logger
from infrastructure.bybit_client import BybitClient
from modules.pair import GridLevel

class OrderSyncService:
    """Сервис синхронизации ордеров с CSV планом"""
    
    def __init__(self, client: BybitClient):
        self.client = client
    
    def sync_orders(self, symbol: str, levels: List[GridLevel]) -> List[GridLevel]:
        """Синхронизирует ордера с биржей"""
        # Получаем текущие ордера с биржи
        open_orders = self.client.get_open_orders(symbol)
        orders_by_price = {o['price']: o for o in open_orders if o['price']}
        
        # Обновляем статус уровней
        for level in levels:
            # Проверяем ордер на покупку
            if level.buy_price in orders_by_price:
                level.buy_order_id = orders_by_price[level.buy_price]['id']
            else:
                # Ордер отсутствует, нужно создать
                self._place_order(symbol, 'buy', level)
            
            # Проверяем ордер на продажу
            if level.sell_price in orders_by_price:
                level.sell_order_id = orders_by_price[level.sell_price]['id']
            else:
                self._place_order(symbol, 'sell', level)
        
        return levels
    
    def _place_order(self, symbol: str, side: str, level: GridLevel):
        """Выставляет ордер для уровня"""
        try:
            price = level.buy_price if side == 'buy' else level.sell_price
            amount = level.buy_amount_usdt / price
            
            order = self.client.place_limit_order(symbol, side, amount, price)
            
            if side == 'buy':
                level.buy_order_id = order.get('id')
            else:
                level.sell_order_id = order.get('id')
            
            logger.info(f"Ордер {side} выставлен: {amount} по {price}")
        except Exception as e:
            logger.error(f"Ошибка выставления ордера: {e}")