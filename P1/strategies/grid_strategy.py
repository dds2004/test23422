# strategies/grid_strategy.py

from typing import List, Dict, Any, Optional, Tuple
from loguru import logger
from strategies.base import BaseStrategy
from models.pair import GridLevel, LevelStatus
from utils.csv_parser import load_grid_levels
from infrastructure.exchange_client import ExchangeClient
from infrastructure.price_cache import PriceCache
import time

class GridStrategy(BaseStrategy):
    """Сеточная стратегия с реальными лимитными ордерами и синхронизацией."""

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.symbol = config.get('symbol', '')
        self.csv_file = config.get('csv_file', '')
        self.levels: List[GridLevel] = config.get('levels', [])
        self.exchange: ExchangeClient = config.get('exchange')
        self.pair_id = config.get('pair_id')
        self.price_cache: PriceCache = config.get('price_cache')
        self.initial_balance = config.get('balance', 1000.0)
        self.trading_service = config.get('trading_service')

        if not self.levels and self.csv_file:
            self.load_levels()

        # Синхронизация при старте
        self.sync_with_exchange()

        logger.info(f"GridStrategy инициализирована для {self.symbol}, уровней: {len(self.levels)}")

    def load_levels(self):
        if self.csv_file:
            self.levels = load_grid_levels(self.csv_file)
            logger.info(f"Загружено {len(self.levels)} уровней из CSV")

    def _validate_and_round(self, level: GridLevel, side: str) -> Tuple[bool, float, float]:
        """Проверяет и округляет цену и количество для ордера."""
        if side == 'buy':
            price = level.buy_price
            amount = level.buy_amount_usdt / price
        else:  # sell
            price = level.sell_price
            amount = level.bought_coins

        if amount <= 0:
            return False, 0.0, 0.0

        # Округляем
        amount = self.exchange.round_amount(self.symbol, amount)
        price = self.exchange.round_price(self.symbol, price)

        # Валидация
        valid, msg = self.exchange.validate_order(self.symbol, side, amount, price)
        if not valid:
            logger.warning(f"Невалидный ордер уровня {level.level_id}: {msg}")
            return False, 0.0, 0.0

        return True, amount, price

    # ========== СИНХРОНИЗАЦИЯ ==========
    def sync_with_exchange(self):
        if not self.exchange:
            logger.warning("Нет клиента биржи, синхронизация невозможна")
            return

        try:
            open_orders = self.exchange.get_open_orders(self.symbol)
            orders_dict = {o['id']: o for o in open_orders}

            for level in self.levels:
                # Проверяем BUY ордер
                if level.buy_order_id and level.buy_order_id in orders_dict:
                    order = orders_dict[level.buy_order_id]
                    if order['status'] == 'open':
                        level.status = LevelStatus.BUY_PENDING
                    elif order['status'] == 'closed':
                        self._handle_buy_filled(level, order)
                elif level.buy_order_id and level.buy_order_id not in orders_dict:
                    level.buy_order_id = None
                    if level.status == LevelStatus.BUY_PENDING:
                        level.status = LevelStatus.IDLE

                # Проверяем SELL ордер
                if level.sell_order_id and level.sell_order_id in orders_dict:
                    order = orders_dict[level.sell_order_id]
                    if order['status'] == 'open':
                        level.status = LevelStatus.SELL_PENDING
                    elif order['status'] == 'closed':
                        self._handle_sell_filled(level, order)
                elif level.sell_order_id and level.sell_order_id not in orders_dict:
                    level.sell_order_id = None
                    if level.status == LevelStatus.SELL_PENDING:
                        level.status = LevelStatus.BOUGHT

            logger.info(f"Синхронизация завершена для {self.symbol}")
        except Exception as e:
            logger.error(f"Ошибка синхронизации: {e}")

    # ========== ОБРАБОТЧИКИ ИСПОЛНЕНИЯ ==========
    def _handle_buy_filled(self, level: GridLevel, order: Dict):
        try:
            filled = order.get('filled', 0) or order.get('amount', 0)
            price = order.get('price', level.buy_price)
            fee = order.get('fee', {})
            fee_cost = fee.get('cost', 0) if isinstance(fee, dict) else 0

            level.bought_coins = filled
            level.is_executed = True
            level.status = LevelStatus.BOUGHT
            level.buy_order_id = None

            if self.trading_service and fee_cost > 0:
                self.trading_service.record_fee(self.symbol, fee_cost)

            logger.info(f"✅ BUY исполнился: {filled:.6f} {self.symbol} по {price:.6f}, комиссия {fee_cost:.4f}")
            self._place_sell_order(level)

        except Exception as e:
            logger.error(f"Ошибка обработки BUY: {e}")

    def _handle_sell_filled(self, level: GridLevel, order: Dict):
        try:
            filled = order.get('filled', 0) or order.get('amount', 0)
            price = order.get('price', level.sell_price)
            fee = order.get('fee', {})
            fee_cost = fee.get('cost', 0) if isinstance(fee, dict) else 0

            if self.trading_service and fee_cost > 0:
                self.trading_service.record_fee(self.symbol, fee_cost)

            level.bought_coins = 0.0
            level.is_executed = False
            level.status = LevelStatus.IDLE
            level.sell_order_id = None

            logger.info(f"✅ SELL исполнился: {filled:.6f} {self.symbol} по {price:.6f}, комиссия {fee_cost:.4f}")
            self._place_buy_order(level)

        except Exception as e:
            logger.error(f"Ошибка обработки SELL: {e}")

    # ========== РАЗМЕЩЕНИЕ ОРДЕРОВ ==========
    def _place_buy_order(self, level: GridLevel):
        if level.status == LevelStatus.BUY_PENDING:
            return
        if not self.exchange:
            return

        valid, amount, price = self._validate_and_round(level, 'buy')
        if not valid:
            return

        order = self.exchange.place_limit_order(self.symbol, 'buy', amount, price)
        if order and 'error' not in order and order.get('id'):
            level.buy_order_id = order['id']
            level.status = LevelStatus.BUY_PENDING
            level.is_executed = False
            logger.info(f"📈 BUY ордер #{order['id']} на {amount:.6f} по {price:.6f}")
        elif order and 'error' in order:
            logger.error(f"Ошибка BUY: {order['error']}")
            level.status = LevelStatus.IDLE

    def _place_sell_order(self, level: GridLevel):
        if level.status == LevelStatus.SELL_PENDING:
            return
        if level.bought_coins <= 0:
            logger.warning(f"Нет монет для продажи на уровне {level.level_id}")
            return
        if not self.exchange:
            return

        valid, amount, price = self._validate_and_round(level, 'sell')
        if not valid:
            return

        order = self.exchange.place_limit_order(self.symbol, 'sell', amount, price)
        if order and 'error' not in order and order.get('id'):
            level.sell_order_id = order['id']
            level.status = LevelStatus.SELL_PENDING
            logger.info(f"📉 SELL ордер #{order['id']} на {amount:.6f} по {price:.6f}")
        elif order and 'error' in order:
            logger.error(f"Ошибка SELL: {order['error']}")
            level.status = LevelStatus.BOUGHT

    # ========== ОСНОВНАЯ ЛОГИКА ==========
    def on_price_update(self, price: float):
        if not self.levels:
            return

        sorted_levels = sorted(self.levels, key=lambda x: x.buy_price)

        for level in sorted_levels:
            if level.status == LevelStatus.IDLE and price <= level.buy_price:
                self._place_buy_order(level)
            elif level.status == LevelStatus.BOUGHT and price >= level.sell_price:
                self._place_sell_order(level)

    def check_orders(self):
        if not self.exchange:
            return

        try:
            open_orders = self.exchange.get_open_orders(self.symbol)
            open_ids = {o['id'] for o in open_orders}

            for level in self.levels:
                if level.buy_order_id and level.buy_order_id not in open_ids:
                    order = self.exchange.fetch_order(level.buy_order_id, self.symbol)
                    if order and order.get('status') == 'closed':
                        self._handle_buy_filled(level, order)
                    elif order and order.get('status') == 'canceled':
                        level.buy_order_id = None
                        level.status = LevelStatus.IDLE
                        logger.warning(f"BUY ордер {level.buy_order_id} был отменён")

                if level.sell_order_id and level.sell_order_id not in open_ids:
                    order = self.exchange.fetch_order(level.sell_order_id, self.symbol)
                    if order and order.get('status') == 'closed':
                        self._handle_sell_filled(level, order)
                    elif order and order.get('status') == 'canceled':
                        level.sell_order_id = None
                        level.status = LevelStatus.BOUGHT
                        logger.warning(f"SELL ордер {level.sell_order_id} был отменён")

        except Exception as e:
            logger.error(f"Ошибка в check_orders: {e}")

    def get_levels(self) -> List[GridLevel]:
        return self.levels

    def on_order_filled(self, order: Dict):
        pass

    def on_order_cancelled(self, order: Dict):
        pass

    def sync(self):
        self.sync_with_exchange()