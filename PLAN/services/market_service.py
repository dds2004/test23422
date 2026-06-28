# services/market_service.py

from typing import Dict, List, Optional
from infrastructure.bybit_client import BybitClient
from loguru import logger

class MarketService:
    """Сервис для работы с рыночными данными"""
    
    def __init__(self, client: BybitClient):
        self.client = client
        self.cache = {}
    
    def get_price(self, symbol: str) -> float:
        """Получает текущую цену пары"""
        try:
            ticker = self.client.get_ticker(symbol)
            return ticker.get('last', 0)
        except Exception as e:
            logger.error(f"Ошибка получения цены {symbol}: {e}")
            return 0
    
    def get_prices(self, symbols: List[str]) -> Dict[str, float]:
        """Получает цены для нескольких пар"""
        prices = {}
        for symbol in symbols:
            prices[symbol] = self.get_price(symbol)
        return prices
    
    def get_order_book(self, symbol: str, limit: int = 10) -> Dict:
        """Получает стакан заявок"""
        try:
            order_book = self.client.exchange.fetch_order_book(symbol, limit)
            return order_book
        except Exception as e:
            logger.error(f"Ошибка получения стакана {symbol}: {e}")
            return {}
    
    def get_available_pairs(self) -> List[str]:
        """Получает список доступных пар"""
        try:
            markets = self.client.exchange.load_markets()
            spot_markets = [m for m in markets if m.endswith('/USDT')]
            return spot_markets
        except Exception as e:
            logger.error(f"Ошибка получения списка пар: {e}")
            return []