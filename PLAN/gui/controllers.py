# gui/controllers.py

from PyQt6.QtCore import QObject, pyqtSignal, QTimer
from typing import Dict, Any, List
from loguru import logger

from services.pair_manager import PairManager
from services.trading_service import TradingService
from services.market_service import MarketService
from infrastructure.bybit_client import BybitClient
from services.risk_manager import RiskManager

class BotController(QObject):
    """Контроллер для связи GUI с ботом"""
    
    # Сигналы для обновления GUI
    status_changed = pyqtSignal(str, str)  # pair_id, status
    balance_updated = pyqtSignal(dict)
    orders_updated = pyqtSignal(list)
    log_message = pyqtSignal(str)
    
    def __init__(self):
        super().__init__()
        self.pair_manager = PairManager()
        self.client = None
        self.trading_service = None
        self.market_service = None
        
        self.is_initialized = False
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.update)
        self.update_timer.start(5000)  # 5 секунд
    
    def initialize(self, api_key: str, api_secret: str, testnet: bool = True) -> bool:
        """Инициализирует бота"""
        try:
            self.client = BybitClient(api_key, api_secret, testnet)
            self.market_service = MarketService(self.client)
            
            risk_config = {
                'max_drawdown': 20.0,
                'max_positions': 10,
                'max_position_size': 1000.0
            }
            risk_manager = RiskManager(risk_config)
            self.trading_service = TradingService(self.client, risk_manager)
            
            self.is_initialized = True
            self.log_message.emit("✅ Бот инициализирован")
            return True
        except Exception as e:
            self.log_message.emit(f"❌ Ошибка инициализации: {e}")
            return False
    
    def start_bot_for_pair(self, pair_id: int) -> bool:
        """Запускает бота для пары"""
        if not self.is_initialized:
            self.log_message.emit("❌ Бот не инициализирован")
            return False
        
        pair = self.pair_manager.get_pair(pair_id)
        if not pair:
            self.log_message.emit(f"❌ Пара {pair_id} не найдена")
            return False
        
        levels = self.pair_manager.get_grid_levels(pair_id)
        if not levels:
            self.log_message.emit(f"❌ Нет уровней для {pair.symbol}")
            return False
        
        success = self.trading_service.start_strategy(pair, levels)
        if success:
            pair.status = 'active'
            self.pair_manager.update_pair(pair)
            self.status_changed.emit(str(pair_id), 'active')
            self.log_message.emit(f"✅ Бот запущен для {pair.symbol}")
        else:
            self.log_message.emit(f"❌ Ошибка запуска бота для {pair.symbol}")
        
        return success
    
    def stop_bot_for_pair(self, pair_id: int) -> bool:
        """Останавливает бота для пары"""
        success = self.trading_service.stop_strategy(pair_id)
        if success:
            pair = self.pair_manager.get_pair(pair_id)
            if pair:
                pair.status = 'stopped'
                self.pair_manager.update_pair(pair)
                self.status_changed.emit(str(pair_id), 'stopped')
                self.log_message.emit(f"⏹️ Бот остановлен для {pair.symbol}")
        return success
    
    def update(self):
        """Обновляет состояние (вызывается по таймеру)"""
        if not self.is_initialized:
            return
        
        # Обновляем баланс
        try:
            balance = self.client.get_balance()
            if balance:
                self.balance_updated.emit(balance)
        except Exception as e:
            pass
        
        # Обновляем ордера
        try:
            orders = self.trading_service.get_open_orders()
            if orders:
                self.orders_updated.emit(orders)
        except Exception as e:
            pass
    
    def get_active_pairs(self) -> List[Dict]:
        """Получает список активных пар"""
        pairs = self.pair_manager.get_all_pairs()
        return [p for p in pairs if p.status == 'active']