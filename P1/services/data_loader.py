import ccxt
import pandas as pd
import time
from datetime import datetime, timedelta
import os

class ExchangeDataLoader:
    def __init__(self, exchange_id='bybit', cache_dir='data/historical'):
        self.exchange_id = exchange_id
        self.cache_dir = cache_dir
        os.makedirs(cache_dir, exist_ok=True)
        # Создаем объект биржи
        self.exchange = getattr(ccxt, exchange_id)({
            'enableRateLimit': True,
            'options': {
                'defaultType': 'spot',  # для спота
            }
        })
        # Проверяем, поддерживает ли биржа метод fetch_ohlcv
        if not hasattr(self.exchange, 'fetch_ohlcv'):
            raise Exception(f"Exchange {exchange_id} does not support fetch_ohlcv")

    def fetch_ohlcv(self, symbol='BTC/USDT', timeframe='4h', since=None, limit=1000):
        """
        Получает свечи с биржи.
        symbol: например 'BTC/USDT'
        timeframe: '1m', '5m', '15m', '30m', '1h', '4h', '1d'
        since: timestamp в миллисекундах (опционально)
        limit: максимальное количество свечей за один запрос (обычно 1000)
        """
        try:
            ohlcv = self.exchange.fetch_ohlcv(symbol, timeframe, since, limit)
            return ohlcv
        except Exception as e:
            print(f"Ошибка получения данных: {e}")
            return []

    def get_historical_data(self, symbol, timeframe='4h', period_days=90):
        """
        Получает исторические данные за указанный период (в днях).
        Возвращает DataFrame.
        """
        # Преобразуем символ для биржи (Bybit использует 'BTC/USDT')
        # Если символ пришел как 'BTCUSDT' – переделаем в 'BTC/USDT'
        if '/' not in symbol:
            # Для Bybit обычно формат 'BTC/USDT'
            # Попробуем вставить '/'
            if symbol.endswith('USDT'):
                base = symbol.replace('USDT', '')
                symbol_formatted = f"{base}/USDT"
            else:
                symbol_formatted = symbol
        else:
            symbol_formatted = symbol

        # Определяем лимит для получения данных за период
        # По умолчанию лимит 1000 свечей, но для 4h на 90 дней нужно ~540 свечей
        # Мы можем сделать несколько запросов, чтобы получить больше данных
        limit = 1000
        since = self.exchange.parse8601((datetime.now() - timedelta(days=period_days)).isoformat())
        all_ohlcv = []
        current_since = since

        while True:
            ohlcv = self.fetch_ohlcv(symbol_formatted, timeframe, current_since, limit)
            if not ohlcv:
                break
            all_ohlcv.extend(ohlcv)
            if len(ohlcv) < limit:
                break
            # Обновляем since на время последней свечи + 1 мс
            current_since = ohlcv[-1][0] + 1
            time.sleep(self.exchange.rateLimit / 1000)  # соблюдаем лимиты

        if not all_ohlcv:
            return pd.DataFrame()

        # Преобразуем в DataFrame
        df = pd.DataFrame(all_ohlcv, columns=['timestamp', 'Open', 'High', 'Low', 'Close', 'Volume'])
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        df.set_index('timestamp', inplace=True)
        # Оставляем нужные колонки
        df = df[['Open', 'High', 'Low', 'Close', 'Volume']]
        return df

    def save_to_csv(self, df, filename):
        """Сохраняет DataFrame в CSV"""
        filepath = os.path.join(self.cache_dir, filename)
        df.to_csv(filepath)
        return filepath

    def load_from_csv(self, filename):
        """Загружает DataFrame из CSV"""
        filepath = os.path.join(self.cache_dir, filename)
        if os.path.exists(filepath):
            return pd.read_csv(filepath, index_col=0, parse_dates=True)
        return None