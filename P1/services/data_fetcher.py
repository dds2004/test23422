# services/data_fetcher.py

import ccxt
import pandas as pd
from datetime import datetime, timedelta
import os
import time
import yfinance as yf

class DataFetcher:
    def __init__(self, cache_dir="data/historical"):
        self.cache_dir = cache_dir
        os.makedirs(cache_dir, exist_ok=True)
        self.clients = {}

    def get_client(self, exchange_id='bybit'):
        if exchange_id not in self.clients:
            exchange_class = getattr(ccxt, exchange_id)
            self.clients[exchange_id] = exchange_class({
                'enableRateLimit': True,
                'options': {'defaultType': 'spot'}
            })
        return self.clients[exchange_id]

    def get_historical_data(self, symbol, period="3mo", interval="4h", exchange='bybit'):
        cache_file = self._get_cache_filename(symbol, period, interval, exchange)  # используется
        if os.path.exists(cache_file):
            file_age = datetime.now() - datetime.fromtimestamp(os.path.getmtime(cache_file))
            if file_age.days < 1:
                try:
                    return pd.read_csv(cache_file, index_col=0, parse_dates=True)
                except:
                    pass  # если файл повреждён, перезагрузим

        df = self._fetch_from_exchange(symbol, interval, period, exchange)
        if df is not None and not df.empty:
            df.to_csv(cache_file)
            return df

        # Резерв: Yahoo (только для Bybit)
        if exchange == 'bybit':
            df = self._fetch_from_yahoo(symbol, period, interval)
            if not df.empty:
                df.to_csv(cache_file)
                return df

        return pd.DataFrame()

    def _get_cache_filename(self, symbol, period, interval, exchange):
        """Генерирует имя файла для кэша с учётом биржи"""
        return f"{self.cache_dir}/{exchange}_{symbol}_{period}_{interval}.csv"

    def _fetch_from_exchange(self, symbol, timeframe, period, exchange_id):
        client = self.get_client(exchange_id)
        # Преобразование символа
        if '/' not in symbol:
            if symbol.upper().endswith('USDT'):
                base = symbol.upper().replace('USDT', '')
                symbol_formatted = f"{base}/USDT"
            else:
                symbol_formatted = symbol
        else:
            symbol_formatted = symbol

        days_map = {'1mo': 30, '3mo': 90, '6mo': 180, '1y': 365}
        days = days_map.get(period, 90)
        try:
            since = client.parse8601((datetime.now() - timedelta(days=days)).isoformat())
            all_ohlcv = []
            limit = 1000
            current_since = since
            while True:
                ohlcv = client.fetch_ohlcv(symbol_formatted, timeframe, current_since, limit)
                if not ohlcv:
                    break
                all_ohlcv.extend(ohlcv)
                if len(ohlcv) < limit:
                    break
                current_since = ohlcv[-1][0] + 1
                time.sleep(client.rateLimit / 1000)
            if not all_ohlcv:
                return None
            df = pd.DataFrame(all_ohlcv, columns=['timestamp', 'Open', 'High', 'Low', 'Close', 'Volume'])
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            df.set_index('timestamp', inplace=True)
            return df[['Open', 'High', 'Low', 'Close', 'Volume']]
        except Exception as e:
            print(f"Ошибка загрузки с {exchange_id}: {e}")
            return None

    def _fetch_from_yahoo(self, symbol, period, interval):
        yahoo_symbol = self._convert_to_yahoo_symbol(symbol)
        try:
            df = yf.download(yahoo_symbol, period=period, interval=interval, auto_adjust=False, progress=False)
            if df.empty:
                return pd.DataFrame()
            df = df[['Open', 'High', 'Low', 'Close', 'Volume']]
            return df
        except Exception as e:
            print(f"Ошибка Yahoo: {e}")
            return pd.DataFrame()

    def _convert_to_yahoo_symbol(self, symbol):
        symbol_upper = symbol.upper()
        if symbol_upper.endswith('USDT'):
            base = symbol_upper.replace('USDT', '')
        elif symbol_upper.endswith('USD'):
            base = symbol_upper.replace('USD', '')
        else:
            base = symbol_upper
        mapping = {
            'BTC': 'BTC-USD', 'ETH': 'ETH-USD', 'BAT': 'BAT-USD',
            'SHIB': 'SHIB-USD', 'XRP': 'XRP-USD', 'ADA': 'ADA-USD',
            'DOT': 'DOT-USD', 'LINK': 'LINK-USD', 'LTC': 'LTC-USD',
            'BCH': 'BCH-USD', 'SOL': 'SOL-USD', 'MATIC': 'MATIC-USD',
            'AVAX': 'AVAX-USD', 'UNI': 'UNI-USD', 'ATOM': 'ATOM-USD'
        }
        return mapping.get(base, f"{base}-USD")