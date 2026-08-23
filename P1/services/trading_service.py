# services/trading_service.py

from typing import Dict, Any, List, Optional
from loguru import logger
from infrastructure.exchange_client import ExchangeClient
from strategies.grid_strategy import GridStrategy
from models.pair import PairConfig, GridLevel
from services.risk_manager import RiskManager
from services.notification_service import NotificationService
from infrastructure.price_cache import PriceCache


class TradingService:
    """Торговый сервис с учётом комиссий и улучшенной обработкой ошибок."""

    def __init__(self, clients: Dict[str, ExchangeClient], risk_manager: RiskManager,
                 notification_service: Optional[NotificationService] = None):
        self.clients = clients
        self.risk_manager = risk_manager
        self.notification = notification_service
        self.active_strategies: Dict[int, GridStrategy] = {}
        self.strategy_clients: Dict[int, str] = {}
        
        # Сбор комиссий
        self.total_fees = 0.0  # общая сумма комиссий в USDT
        self.fee_breakdown = {}  # {symbol: fee}

    def start_strategy(self, pair_config: PairConfig, levels: List[GridLevel],
                       price_cache: PriceCache) -> bool:
        try:
            exchange = pair_config.exchange.lower()
            client = self.clients.get(exchange)
            if not client:
                logger.error(f"Клиент для биржи {exchange} не найден")
                return False

            # Передаём сервис в стратегию для учёта комиссий
            strategy = GridStrategy({
                'symbol': pair_config.symbol,
                'csv_file': pair_config.csv_filename,
                'balance': pair_config.max_buy_balance_usdt,
                'levels': levels,
                'exchange': client,
                'exchange_id': exchange,
                'pair_id': pair_config.id,
                'price_cache': price_cache,
                'amount_precision': pair_config.amount_precision,
                'trading_service': self,  # ← передаём ссылку для учёта комиссий
            })

            self.active_strategies[pair_config.id] = strategy
            self.strategy_clients[pair_config.id] = exchange

            logger.info(f"Стратегия запущена для {pair_config.symbol} на {exchange.upper()}")

            if self.notification:
                self.notification.send_message(
                    f"🚀 Запущена стратегия для {pair_config.symbol} на {exchange.upper()}"
                )
            return True

        except Exception as e:
            logger.error(f"Ошибка запуска стратегии: {e}")
            return False

    def stop_strategy(self, pair_id: int) -> bool:
        if pair_id in self.active_strategies:
            exchange = self.strategy_clients.get(pair_id, 'unknown')
            del self.active_strategies[pair_id]
            del self.strategy_clients[pair_id]
            logger.info(f"Стратегия остановлена для пары {pair_id}")
            if self.notification:
                self.notification.send_message(f"⏹️ Стратегия для пары {pair_id} остановлена")
            return True
        return False

    def record_fee(self, symbol: str, fee: float):
        """Записывает комиссию для статистики."""
        self.total_fees += fee
        self.fee_breakdown[symbol] = self.fee_breakdown.get(symbol, 0) + fee
        logger.debug(f"Комиссия {fee:.6f} USDT для {symbol}, всего: {self.total_fees:.6f}")

    def get_fees(self) -> Dict:
        """Возвращает статистику комиссий."""
        return {
            'total': self.total_fees,
            'by_symbol': self.fee_breakdown
        }

    def place_order(self, pair_id: int, symbol: str, side: str, amount: float, price: float,
                    pair_config: PairConfig) -> Dict:
        client = self.clients.get(pair_config.exchange.lower())
        if not client:
            logger.error(f"Нет клиента для биржи {pair_config.exchange}")
            return {}

        if not self.risk_manager.check_order_allowed(pair_config, amount * price):
            logger.warning(f"Ордер не разрешён риск-менеджером: {symbol} {side} {amount}@{price}")
            return {}

        order = client.place_limit_order(symbol, side, amount, price)
        if order and 'error' not in order:
            # Извлекаем комиссию из ордера, если она есть
            fee = order.get('fee', {})
            fee_cost = fee.get('cost', 0) if isinstance(fee, dict) else 0
            if fee_cost > 0:
                self.record_fee(symbol, fee_cost)
            if self.notification:
                self.notification.send_message(
                    f"📊 Ордер {side.upper()} {amount:.4f} @ {price:.6f} на {symbol}"
                )
        elif order and 'error' in order:
            logger.error(f"Ошибка при размещении ордера: {order['error']}")
        return order

    def cancel_order(self, pair_id: int, order_id: str, symbol: str, exchange: str) -> bool:
        client = self.clients.get(exchange.lower())
        if not client:
            return False
        return client.cancel_order(order_id, symbol)

    def get_open_orders(self, exchange: Optional[str] = None, symbol: Optional[str] = None) -> List[Dict]:
        if exchange:
            client = self.clients.get(exchange.lower())
            if client:
                return client.get_open_orders(symbol)
            return []
        all_orders = []
        for ex, client in self.clients.items():
            all_orders.extend(client.get_open_orders(symbol))
        return all_orders

    def update(self):
        for pair_id, strategy in list(self.active_strategies.items()):
            try:
                price = strategy.price_cache.get_price(strategy.symbol, strategy.exchange)
                if price is not None and price > 0:
                    strategy.on_price_update(price)
                else:
                    logger.debug(f"Цена для {strategy.symbol} не получена")
            except Exception as e:
                logger.error(f"Ошибка обновления стратегии {pair_id}: {e}")

    def get_strategy(self, pair_id: int) -> Optional[GridStrategy]:
        return self.active_strategies.get(pair_id)

    def get_active_pairs(self) -> List[int]:
        return list(self.active_strategies.keys())

    def is_pair_active(self, pair_id: int) -> bool:
        return pair_id in self.active_strategies