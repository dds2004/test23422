# gui/controllers.py

from PyQt6.QtCore import QObject, pyqtSignal, QTimer
from typing import Dict, Any, List
from loguru import logger

from services.pair_manager import PairManager
from services.trading_service import TradingService
from services.market_service import MarketService
from infrastructure.exchange_client import ExchangeClient
from infrastructure.credential_manager import CredentialManager
from services.risk_manager import RiskManager
from services.notification_service import NotificationService
from services.settings_manager import SettingsManager
from infrastructure.price_cache import PriceCache


class BotController(QObject):
    """Контроллер для связи GUI с бизнес-логикой."""
    
    status_changed = pyqtSignal(str, str)   # pair_id, status
    balance_updated = pyqtSignal(dict)      # обновление баланса
    orders_updated = pyqtSignal(list)       # обновление ордеров
    log_message = pyqtSignal(str)           # сообщение в лог
    theme_changed = pyqtSignal(str)         # смена темы

    def __init__(self):
        super().__init__()
        self.pair_manager = PairManager()
        self.settings = SettingsManager()
        self.cred_manager = CredentialManager()
        self.price_cache = PriceCache(
            update_interval=self.settings.get('cache.price_update_interval_sec', 5)
        )
        self.notification = NotificationService(
            bot_token=self.settings.get('telegram.bot_token'),
            chat_id=self.settings.get('telegram.chat_id')
        )
        self.clients: Dict[str, ExchangeClient] = {}
        self.trading_service: TradingService = None
        self.market_service = None
        self.risk_manager = RiskManager({})
        self.is_initialized = False

        # Таймер обновления
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.update)
        interval = self.settings.get('gui.update_interval_ms', 1000)
        self.update_timer.start(interval)

        # Инициализация клиентов
        self._init_clients()

    # ========== МАСКИРОВКА КЛЮЧЕЙ ==========
    def _mask_key(self, key: str) -> str:
        """Маскирует API-ключ: первые 5 + последние 4 символа."""
        if not key or len(key) < 9:
            return "***"
        return f"{key[:5]}...{key[-4:]}"

    def _init_clients(self):
        """Создаёт клиенты для всех бирж, для которых есть ключи."""
        supported = self.settings.get('exchange.supported', ['bybit', 'mexc'])
        for ex in supported:
            creds = self.cred_manager.get_api_keys(ex)
            if creds and creds.get('api_key') and creds.get('api_secret'):
                try:
                    client = ExchangeClient(ex, self.cred_manager)
                    self.clients[ex] = client
                    # Логируем маскированный ключ
                    masked = self._mask_key(creds['api_key'])
                    logger.info(f"Клиент {ex} инициализирован (ключ: {masked})")
                except Exception as e:
                    logger.error(f"Ошибка инициализации клиента {ex}: {e}")
            else:
                logger.warning(f"Нет ключей для {ex}, клиент не создан")

        if self.clients:
            self.risk_manager = RiskManager({})
            self.trading_service = TradingService(
                self.clients,
                self.risk_manager,
                self.notification
            )
            self.market_service = MarketService(self.clients)
            self.is_initialized = True
            self.log_message.emit(f"✅ Бот инициализирован, биржи: {list(self.clients.keys())}")
        else:
            self.log_message.emit("⚠️ Нет доступных клиентов, проверьте API-ключи")

    def reload_clients(self):
        """Перезагружает клиенты после изменения ключей."""
        self._init_clients()
        if self.trading_service:
            self.trading_service.clients = self.clients
        if self.market_service:
            self.market_service.clients = self.clients
        self.log_message.emit("🔄 Клиенты перезагружены")

    # ========== УПРАВЛЕНИЕ СТРАТЕГИЯМИ ==========
    def start_bot_for_pair(self, pair_id: int) -> bool:
        if not self.is_initialized or not self.trading_service:
            self.log_message.emit("❌ Бот не инициализирован")
            return False

        pair = self.pair_manager.get_pair(pair_id)
        if not pair:
            self.log_message.emit(f"❌ Пара {pair_id} не найдена")
            return False

        if pair.exchange.lower() not in self.clients:
            self.log_message.emit(f"❌ Нет клиента для биржи {pair.exchange}")
            return False

        levels = self.pair_manager.get_grid_levels(pair_id)
        if not levels:
            self.log_message.emit(f"❌ Нет уровней для {pair.symbol}")
            return False

        success = self.trading_service.start_strategy(pair, levels, self.price_cache)
        if success:
            pair.status = 'active'
            self.pair_manager.update_pair(pair)
            self.status_changed.emit(str(pair_id), 'active')
            self.log_message.emit(f"✅ Бот запущен для {pair.symbol} на {pair.exchange}")
        else:
            self.log_message.emit(f"❌ Ошибка запуска бота для {pair.symbol}")
        return success

    def stop_bot_for_pair(self, pair_id: int) -> bool:
        if not self.trading_service:
            return False
        success = self.trading_service.stop_strategy(pair_id)
        if success:
            pair = self.pair_manager.get_pair(pair_id)
            if pair:
                pair.status = 'stopped'
                self.pair_manager.update_pair(pair)
                self.status_changed.emit(str(pair_id), 'stopped')
                self.log_message.emit(f"⏹️ Бот остановлен для {pair.symbol}")
        return success

    # ========== ОБНОВЛЕНИЕ ==========
    def update(self):
        if not self.is_initialized or not self.trading_service:
            return

        # Обновляем цены в кэше для активных пар
        active_pairs = self.pair_manager.get_all_pairs()
        active_pairs = [p for p in active_pairs if p.status == 'active']
        if active_pairs:
            by_exchange = {}
            for p in active_pairs:
                ex = p.exchange.lower()
                by_exchange.setdefault(ex, []).append(p.symbol)
            for ex, symbols in by_exchange.items():
                client = self.clients.get(ex)
                if client:
                    self.price_cache.update_many(symbols, client)

        # Обновляем стратегии
        self.trading_service.update()

        # Обновляем балансы
        balances = self.get_balances()
        if balances:
            self.balance_updated.emit(balances)

    # ========== ПОЛУЧЕНИЕ ДАННЫХ ==========
    def get_balances(self) -> Dict[str, Dict]:
        """Возвращает балансы по биржам."""
        result = {}
        for ex, client in self.clients.items():
            try:
                balance = client.get_balance()
                if balance and 'error' not in balance:
                    result[ex] = balance
                else:
                    logger.warning(f"Ошибка получения баланса {ex}: {balance.get('error', '')}")
            except Exception as e:
                logger.error(f"Ошибка получения баланса {ex}: {e}")
        return result

    def get_active_pairs(self) -> List[Dict]:
        pairs = self.pair_manager.get_all_pairs()
        return [p for p in pairs if p.status == 'active']

    def get_fees(self) -> Dict:
        """Возвращает статистику комиссий из TradingService."""
        if self.trading_service:
            return self.trading_service.get_fees()
        return {'total': 0.0, 'by_symbol': {}}