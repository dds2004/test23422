# infrastructure/exchange_client.py

import ccxt
import os
from typing import Dict, List, Optional, Any, Tuple
from loguru import logger
from dotenv import load_dotenv
from infrastructure.credential_manager import CredentialManager
import time

load_dotenv()

class ExchangeClient:
    """Унифицированный клиент для Bybit и MEXC с улучшенной обработкой ошибок и фильтрами."""

    SUPPORTED_EXCHANGES = ['bybit', 'mexc']
    
    # Карта ошибок Bybit (на основе SKILL.md)
    ERROR_MAP = {
        10001: "Неверный параметр запроса",
        10002: "Время запроса истекло (синхронизируйте системные часы)",
        10003: "Неверный API-ключ (проверьте ключ и окружение testnet/mainnet)",
        10004: "Ошибка подписи (проверьте ключ и метод подписи)",
        10005: "Недостаточно прав (проверьте разрешения API-ключа)",
        10006: "Превышен лимит запросов (подождите и повторите)",
        10010: "IP-адрес не в белом списке (добавьте текущий IP)",
        10014: "Дублирующийся запрос (проверьте orderLinkId)",
        10016: "Внутренняя ошибка сервера (повторите позже)",
        110001: "Ордер не найден",
        110003: "Цена вне допустимого диапазона",
        110004: "Недостаточно средств на кошельке",
        110007: "Недостаточно доступного баланса (возможно, заблокирован другими ордерами)",
        110008: "Ордер уже завершён",
        110020: "Превышен лимит активных ордеров",
        110021: "Превышен лимит открытых позиций",
        110040: "Ордер может привести к ликвидации",
        110057: "Неверные параметры TP/SL",
        110072: "Дублирующийся orderLinkId",
        110094: "Сумма ордера ниже минимальной",
        170005: "Слишком много спотовых ордеров (превышен лимит)",
        170121: "Неверный символ (проверьте название пары)",
        170124: "Сумма слишком большая",
        170131: "Недостаточно баланса для спотовой торговли",
        170132: "Цена слишком высокая",
        170133: "Цена слишком низкая",
        170136: "Количество ниже минимального",
        170140: "Стоимость ордера ниже минимальной",
        170810: "Превышен лимит активных ордеров",
    }

    def __init__(self, exchange_id: str, credential_manager: CredentialManager = None):
        self.exchange_id = exchange_id.lower()
        if self.exchange_id not in self.SUPPORTED_EXCHANGES:
            raise ValueError(f"Unsupported exchange: {exchange_id}")
        
        self.cred_manager = credential_manager or CredentialManager()
        self._init_client()
        self._markets_cache = None
        self._fee_cache = {}  # symbol -> fee_rate
        self._load_markets()
        
    def _init_client(self):
        """Инициализирует клиент CCXT с ключами из менеджера."""
        creds = self.cred_manager.get_api_keys(self.exchange_id)
        if not creds or not creds.get('api_key') or not creds.get('api_secret'):
            logger.warning(f"API ключи для {self.exchange_id} не найдены")
            api_key = ''
            api_secret = ''
        else:
            api_key = creds['api_key']
            api_secret = creds['api_secret']
        
        exchange_class = getattr(ccxt, self.exchange_id)
        self.exchange = exchange_class({
            'apiKey': api_key,
            'secret': api_secret,
            'enableRateLimit': True,  # ← CCXT автоматически управляет задержками
            'options': {'defaultType': 'spot'}
        })
        # Для Bybit testnet
        if self.exchange_id == 'bybit':
            testnet = os.getenv('BYBIT_TESTNET', 'true').lower() in ('true', '1', 'yes')
            if testnet:
                self.exchange.set_sandbox_mode(True)
        logger.info(f"ExchangeClient инициализирован: {self.exchange_id} (rateLimit={self.exchange.rateLimit}ms)")

    def reload_keys(self):
        """Перезагружает ключи (например, после изменения в настройках)."""
        self._init_client()

    # ========== ИНСТРУМЕНТЫ ==========
    def _load_markets(self):
        """Загружает и кэширует информацию о рынках."""
        try:
            self._markets_cache = self.exchange.load_markets()
            logger.info(f"Загружено {len(self._markets_cache)} инструментов для {self.exchange_id}")
        except Exception as e:
            logger.error(f"Ошибка загрузки маркетов: {e}")
            self._markets_cache = {}

    def get_instrument_info(self, symbol: str) -> Dict:
        """Возвращает информацию об инструменте с фильтрами."""
        if not self._markets_cache:
            self._load_markets()
        market = self._markets_cache.get(symbol)
        if not market:
            # Пробуем загрузить заново
            self._load_markets()
            market = self._markets_cache.get(symbol)
        return market or {}

    def get_precision(self, symbol: str) -> Tuple[int, int]:
        """Возвращает точность цены и количества для символа."""
        info = self.get_instrument_info(symbol)
        if info:
            price_prec = info.get('precision', {}).get('price')
            amount_prec = info.get('precision', {}).get('amount')
            # Если точность не задана, берём из market['info'] или ставим значения по умолчанию
            if price_prec is None:
                price_prec = 6
            if amount_prec is None:
                amount_prec = 6
            return int(price_prec), int(amount_prec)
        return 6, 6

    def get_limits(self, symbol: str) -> Dict:
        """Возвращает лимиты для символа."""
        info = self.get_instrument_info(symbol)
        if info:
            return info.get('limits', {})
        return {}

    def get_min_notional(self, symbol: str) -> float:
        """Возвращает минимальную стоимость ордера."""
        info = self.get_instrument_info(symbol)
        if info:
            min_notional = info.get('limits', {}).get('cost', {}).get('min', 0)
            return float(min_notional) if min_notional else 0.0
        return 0.0

    def round_price(self, symbol: str, price: float) -> float:
        """Округляет цену до допустимой точности."""
        prec = self.get_precision(symbol)[0]
        return round(price, prec)

    def round_amount(self, symbol: str, amount: float) -> float:
        """Округляет количество до допустимой точности."""
        prec = self.get_precision(symbol)[1]
        return round(amount, prec)

    def validate_order(self, symbol: str, side: str, amount: float, price: float) -> Tuple[bool, str]:
        """Проверяет, соответствует ли ордер минимальным требованиям."""
        info = self.get_instrument_info(symbol)
        if not info:
            return False, f"Инструмент {symbol} не найден"
        
        limits = info.get('limits', {})
        min_amount = limits.get('amount', {}).get('min', 0)
        min_cost = limits.get('cost', {}).get('min', 0)
        min_price = limits.get('price', {}).get('min', 0)
        
        if amount <= 0:
            return False, f"Количество должно быть > 0"
        if min_amount > 0 and amount < min_amount:
            return False, f"Количество {amount} меньше минимального {min_amount}"
        if price <= 0:
            return False, f"Цена должна быть > 0"
        if min_price > 0 and price < min_price:
            return False, f"Цена {price} меньше минимальной {min_price}"
        if min_cost > 0 and amount * price < min_cost:
            return False, f"Стоимость ордера {amount * price} меньше минимальной {min_cost}"
        
        return True, "OK"

    # ========== ОБРАБОТКА ОШИБОК ==========
    def _handle_error(self, error: Exception, operation: str, symbol: str = None):
        """Централизованная обработка ошибок с картой кодов."""
        error_str = str(error)
        
        # Пытаемся извлечь код ошибки из CCXT-исключения
        error_code = None
        if hasattr(error, 'code'):
            error_code = error.code
        elif hasattr(error, 'args') and len(error.args) > 0:
            if isinstance(error.args[0], dict):
                error_code = error.args[0].get('code') or error.args[0].get('retCode')
        
        # Если код найден, ищем в карте
        if error_code and error_code in self.ERROR_MAP:
            user_msg = self.ERROR_MAP[error_code]
            logger.error(f"{operation} [{symbol}]: код {error_code} - {user_msg}")
            return user_msg
        
        # Обработка специфических CCXT-исключений
        if isinstance(error, ccxt.InsufficientFunds):
            msg = "Недостаточно средств на балансе"
            logger.error(f"{operation}: {msg}")
            return msg
        elif isinstance(error, ccxt.BadSymbol):
            msg = f"Неверный символ {symbol}"
            logger.error(f"{operation}: {msg}")
            return msg
        elif isinstance(error, ccxt.OrderNotFound):
            msg = f"Ордер не найден (возможно, уже исполнен или отменён)"
            logger.error(f"{operation}: {msg}")
            return msg
        elif isinstance(error, ccxt.RateLimitExceeded):
            msg = "Превышен лимит запросов. Подождите 1-2 секунды."
            logger.error(f"{operation}: {msg}")
            return msg
        elif isinstance(error, ccxt.NetworkError):
            msg = "Ошибка сети. Проверьте интернет-соединение."
            logger.error(f"{operation}: {msg}")
            return msg
        elif isinstance(error, ccxt.AuthenticationError):
            msg = "Ошибка аутентификации. Проверьте API-ключи."
            logger.error(f"{operation}: {msg}")
            return msg
        elif isinstance(error, ccxt.PermissionDenied):
            msg = "Недостаточно прав для операции. Проверьте разрешения API-ключа."
            logger.error(f"{operation}: {msg}")
            return msg
        
        # Неизвестная ошибка
        logger.error(f"{operation} [{symbol}]: неизвестная ошибка - {error_str}")
        return f"Ошибка: {error_str[:200]}"

    # ========== API МЕТОДЫ С ОБРАБОТКОЙ ОШИБОК ==========
    def get_balance(self) -> Dict:
        try:
            balance = self.exchange.fetch_balance()
            return {
                'total': balance.get('total', {}),
                'free': balance.get('free', {}),
                'used': balance.get('used', {})
            }
        except Exception as e:
            error_msg = self._handle_error(e, "get_balance")
            return {'error': error_msg}

    def get_ticker(self, symbol: str) -> Dict:
        try:
            ticker = self.exchange.fetch_ticker(symbol)
            return {
                'symbol': ticker.get('symbol'),
                'last': ticker.get('last', 0),
                'bid': ticker.get('bid', 0),
                'ask': ticker.get('ask', 0),
                'high': ticker.get('high', 0),
                'low': ticker.get('low', 0),
                'volume': ticker.get('volume', 0)
            }
        except Exception as e:
            self._handle_error(e, "get_ticker", symbol)
            return {}

    def fetch_tickers(self, symbols: List[str] = None) -> Dict:
        try:
            if symbols:
                return self.exchange.fetch_tickers(symbols)
            else:
                return self.exchange.fetch_tickers()
        except Exception as e:
            self._handle_error(e, "fetch_tickers")
            return {}

    def get_open_orders(self, symbol: str = None) -> List[Dict]:
        try:
            return self.exchange.fetch_open_orders(symbol)
        except Exception as e:
            self._handle_error(e, "get_open_orders", symbol)
            return []

    def fetch_order(self, order_id: str, symbol: str) -> Dict:
        try:
            return self.exchange.fetch_order(order_id, symbol)
        except Exception as e:
            self._handle_error(e, "fetch_order", symbol)
            return {}

    def place_limit_order(self, symbol: str, side: str, amount: float, price: float) -> Dict:
        try:
            # Проверяем и округляем
            amount = self.round_amount(symbol, amount)
            price = self.round_price(symbol, price)
            # Валидация
            valid, msg = self.validate_order(symbol, side, amount, price)
            if not valid:
                logger.error(f"Невалидный ордер: {msg}")
                return {'error': msg}
            order = self.exchange.create_order(symbol, 'limit', side, amount, price)
            return order
        except Exception as e:
            error_msg = self._handle_error(e, "place_limit_order", symbol)
            return {'error': error_msg}

    def place_market_order(self, symbol: str, side: str, amount: float) -> Dict:
        try:
            amount = self.round_amount(symbol, amount)
            order = self.exchange.create_order(symbol, 'market', side, amount)
            return order
        except Exception as e:
            self._handle_error(e, "place_market_order", symbol)
            return {}

    def cancel_order(self, order_id: str, symbol: str) -> bool:
        try:
            self.exchange.cancel_order(order_id, symbol)
            return True
        except Exception as e:
            self._handle_error(e, "cancel_order", symbol)
            return False

    def fetch_ohlcv(self, symbol: str, timeframe: str = '4h', limit: int = 1000) -> List:
        try:
            return self.exchange.fetch_ohlcv(symbol, timeframe, limit=limit)
        except Exception as e:
            self._handle_error(e, "fetch_ohlcv", symbol)
            return []

    def get_fee_rate(self, symbol: str) -> float:
        """Получает комиссию для символа (кэширует)."""
        if symbol in self._fee_cache:
            return self._fee_cache[symbol]
        try:
            # Для Bybit используем специальный эндпоинт
            if self.exchange_id == 'bybit':
                response = self.exchange.publicGetV5MarketInstrumentsInfo({
                    'category': 'spot',
                    'symbol': symbol
                })
                if response and 'result' in response and 'list' in response['result']:
                    info = response['result']['list'][0]
                    # Комиссия в Bybit хранится как makerFeeRate / takerFeeRate
                    maker = float(info.get('makerFee', '0'))
                    taker = float(info.get('takerFee', '0'))
                    fee = max(maker, taker)  # берём максимальную
                else:
                    fee = 0.001  # дефолт 0.1%
            else:
                # Для MEXC через CCXT
                markets = self._markets_cache
                if markets and symbol in markets:
                    fee = markets[symbol].get('maker', 0.001)
                else:
                    fee = 0.001
            self._fee_cache[symbol] = fee
            return fee
        except Exception as e:
            logger.warning(f"Не удалось получить комиссию для {symbol}: {e}")
            return 0.001  # дефолт 0.1%