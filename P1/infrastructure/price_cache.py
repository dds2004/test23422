# infrastructure/price_cache.py
import time
from typing import Dict, Optional, List
from loguru import logger
from infrastructure.exchange_client import ExchangeClient

class PriceCache:
    """Кэширование цен с периодическим обновлением"""
    
    def __init__(self, update_interval: int = 5):
        self._cache: Dict[str, float] = {}
        self._last_update: Dict[str, float] = {}
        self.update_interval = update_interval  # секунд

    def get_price(self, symbol: str, client: ExchangeClient) -> Optional[float]:
        """Получает цену из кэша или запрашивает, если устарела"""
        now = time.time()
        if symbol in self._cache and now - self._last_update.get(symbol, 0) < self.update_interval:
            return self._cache[symbol]

        # Обновляем
        try:
            ticker = client.get_ticker(symbol)
            price = ticker.get('last')
            if price is not None:
                self._cache[symbol] = price
                self._last_update[symbol] = now
                return price
        except Exception as e:
            logger.error(f"Ошибка получения цены {symbol}: {e}")
        return None

    def update_many(self, symbols: List[str], client: ExchangeClient):
        """Массовое обновление цен для списка символов"""
        try:
            tickers = client.fetch_tickers(symbols) if hasattr(client, 'fetch_tickers') else {}
            now = time.time()
            for symbol in symbols:
                ticker = tickers.get(symbol)
                if ticker and 'last' in ticker:
                    self._cache[symbol] = ticker['last']
                    self._last_update[symbol] = now
        except Exception as e:
            logger.error(f"Ошибка массового обновления цен: {e}")