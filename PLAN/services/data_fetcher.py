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
        # Используем Bybit как основной источник (публичные данные, ключи не нужны)
        self.exchange = ccxt.bybit({
            'enableRateLimit': True,
            'options': {
                'defaultType': 'spot',
            }
        })
        self.use_yahoo_fallback = True  # если Bybit не сработает

    def get_historical_data(self, symbol, period="3mo", interval="4h"):
        """
        Загружает исторические данные.
        Сначала пытается через Bybit (CCXT), потом через Yahoo Finance.
        """
        # Проверяем кэш
        cache_file = self._get_cache_filename(symbol, period, interval)
        if os.path.exists(cache_file):
            file_age = datetime.now() - datetime.fromtimestamp(os.path.getmtime(cache_file))
            if file_age.days < 1:
                print(f"📂 Загружаем из кэша: {cache_file}")
                return pd.read_csv(cache_file, index_col=0, parse_dates=True)

        # Пытаемся загрузить с биржи
        print(f"🌐 Загружаем данные с Bybit для {symbol}...")
        df = self._fetch_from_exchange(symbol, interval, period)
        if df is not None and not df.empty:
            df.to_csv(cache_file)
            print(f"✅ Загружено {len(df)} свечей с Bybit")
            self._print_info(df)
            return df

        # Резерв: Yahoo Finance
        if self.use_yahoo_fallback:
            print("🔄 Пробуем Yahoo Finance...")
            df = self._fetch_from_yahoo(symbol, period, interval)
            if not df.empty:
                df.to_csv(cache_file)
                print(f"✅ Загружено {len(df)} свечей с Yahoo")
                self._print_info(df)
                return df

        print("❌ Не удалось загрузить данные")
        return pd.DataFrame()

    def _fetch_from_exchange(self, symbol, timeframe, period):
        """
        Загружает данные с Bybit через CCXT.
        """
        # Преобразуем символ в формат 'BTC/USDT'
        if '/' not in symbol:
            if symbol.upper().endswith('USDT'):
                base = symbol.upper().replace('USDT', '')
                symbol_formatted = f"{base}/USDT"
            elif symbol.upper().endswith('USD'):
                base = symbol.upper().replace('USD', '')
                symbol_formatted = f"{base}/USD"
            else:
                symbol_formatted = symbol
        else:
            symbol_formatted = symbol

        # Определяем количество дней для периода
        days_map = {'1mo': 30, '3mo': 90, '6mo': 180, '1y': 365}
        days = days_map.get(period, 90)

        try:
            since = self.exchange.parse8601((datetime.now() - timedelta(days=days)).isoformat())
            all_ohlcv = []
            limit = 1000  # максимум за один запрос
            current_since = since

            while True:
                ohlcv = self.exchange.fetch_ohlcv(symbol_formatted, timeframe, current_since, limit)
                if not ohlcv:
                    break
                all_ohlcv.extend(ohlcv)
                if len(ohlcv) < limit:
                    break
                current_since = ohlcv[-1][0] + 1
                time.sleep(self.exchange.rateLimit / 1000)  # пауза для соблюдения лимитов

            if not all_ohlcv:
                return None

            df = pd.DataFrame(all_ohlcv, columns=['timestamp', 'Open', 'High', 'Low', 'Close', 'Volume'])
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            df.set_index('timestamp', inplace=True)
            df = df[['Open', 'High', 'Low', 'Close', 'Volume']]
            return df
        except Exception as e:
            print(f"⚠️ Ошибка загрузки с Bybit: {e}")
            return None

    def _fetch_from_yahoo(self, symbol, period, interval):
        """
        Загружает данные с Yahoo Finance.
        """
        yahoo_symbol = self._convert_to_yahoo_symbol(symbol)
        try:
            df = yf.download(yahoo_symbol, period=period, interval=interval, auto_adjust=False, progress=False)
            if df.empty:
                return pd.DataFrame()
            df = df[['Open', 'High', 'Low', 'Close', 'Volume']]
            return df
        except Exception as e:
            print(f"⚠️ Ошибка загрузки с Yahoo: {e}")
            return pd.DataFrame()

    def _convert_to_yahoo_symbol(self, symbol):
        """Преобразует символ для Yahoo Finance"""
        symbol_upper = symbol.upper()
        if symbol_upper.endswith('USDT'):
            base = symbol_upper.replace('USDT', '')
        elif symbol_upper.endswith('USD'):
            base = symbol_upper.replace('USD', '')
        else:
            base = symbol_upper

        mapping = {
            'BTC': 'BTC-USD',
            'ETH': 'ETH-USD',
            'BAT': 'BAT-USD',
            'SHIB': 'SHIB-USD',
            'XRP': 'XRP-USD',
            'ADA': 'ADA-USD',
            'DOT': 'DOT-USD',
            'LINK': 'LINK-USD',
            'LTC': 'LTC-USD',
            'BCH': 'BCH-USD',
            'SOL': 'SOL-USD',
            'MATIC': 'MATIC-USD',
            'AVAX': 'AVAX-USD',
            'UNI': 'UNI-USD',
            'ATOM': 'ATOM-USD'
        }
        return mapping.get(base, f"{base}-USD")

    def _get_cache_filename(self, symbol, period, interval):
        """Генерирует имя файла для кэша"""
        return f"{self.cache_dir}/{symbol}_{period}_{interval}.csv"

    def _print_info(self, df):
        """Выводит информацию о загруженных данных"""
        if not df.empty:
            print(f"   Период: с {df.index[0]} по {df.index[-1]}")
            print(f"   Цена: {df['Close'].min():.2f} - {df['Close'].max():.2f}")