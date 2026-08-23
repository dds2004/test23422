# services/pair_manager.py

import sqlite3
import os
from datetime import datetime
from typing import List, Optional
from models.pair import PairConfig, PairStatus, GridLevel, LevelStatus
from utils.csv_parser import load_grid_levels, save_grid_levels

class PairManager:
    """Управление парами через SQLite БД"""

    def __init__(self, db_path: str = "data/bot_state.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        """Создаёт таблицы, если их нет, и добавляет недостающие колонки (миграция)"""
        os.makedirs("data", exist_ok=True)

        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            # Таблица пар
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS pairs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT UNIQUE NOT NULL,
                    display_name TEXT NOT NULL,
                    exchange TEXT DEFAULT 'bybit',
                    price_precision INTEGER DEFAULT 2,
                    amount_precision INTEGER DEFAULT 5,
                    check_interval_sec INTEGER DEFAULT 5,
                    mode TEXT DEFAULT 'sync',
                    cancel_on_start INTEGER DEFAULT 0,
                    max_open_orders INTEGER DEFAULT 30,
                    max_buy_balance_usdt REAL DEFAULT 1000.0,
                    min_balance_usdt REAL DEFAULT 50.0,
                    stop_loss_percent REAL,
                    status TEXT DEFAULT 'stopped',
                    csv_filename TEXT,
                    total_bought_usdt REAL DEFAULT 0,
                    total_sold_usdt REAL DEFAULT 0,
                    current_pnl_usdt REAL DEFAULT 0,
                    current_pnl_percent REAL DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Миграция: добавляем колонку exchange, если её нет
            cursor.execute("PRAGMA table_info(pairs)")
            columns = [col[1] for col in cursor.fetchall()]
            if 'exchange' not in columns:
                cursor.execute("ALTER TABLE pairs ADD COLUMN exchange TEXT DEFAULT 'bybit'")
                print("✅ Добавлена колонка exchange в таблицу pairs")

            # Таблица уровней сетки
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS grid_levels (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    pair_id INTEGER NOT NULL,
                    level_id INTEGER NOT NULL,
                    buy_price REAL NOT NULL,
                    buy_amount_usdt REAL NOT NULL,
                    sell_price REAL NOT NULL,
                    buy_order_id TEXT,
                    sell_order_id TEXT,
                    is_executed INTEGER DEFAULT 0,
                    executed_at TIMESTAMP,
                    FOREIGN KEY (pair_id) REFERENCES pairs (id) ON DELETE CASCADE,
                    UNIQUE(pair_id, level_id)
                )
            """)

            # Миграция: добавляем колонки bought_coins и status, если их нет
            cursor.execute("PRAGMA table_info(grid_levels)")
            grid_columns = [col[1] for col in cursor.fetchall()]
            if 'bought_coins' not in grid_columns:
                cursor.execute("ALTER TABLE grid_levels ADD COLUMN bought_coins REAL DEFAULT 0")
                print("✅ Добавлена колонка bought_coins в таблицу grid_levels")
            if 'status' not in grid_columns:
                cursor.execute("ALTER TABLE grid_levels ADD COLUMN status TEXT DEFAULT 'idle'")
                print("✅ Добавлена колонка status в таблицу grid_levels")

            conn.commit()

    def add_pair(self, config: PairConfig) -> int:
        """Добавляет новую пару"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            cursor.execute("""
                INSERT OR REPLACE INTO pairs (
                    symbol, display_name, exchange, price_precision, amount_precision,
                    check_interval_sec, mode, cancel_on_start,
                    max_open_orders, max_buy_balance_usdt, min_balance_usdt,
                    stop_loss_percent, status, csv_filename
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                config.symbol,
                config.display_name or config.symbol,
                config.exchange,
                config.price_precision,
                config.amount_precision,
                config.check_interval_sec,
                config.mode,
                1 if config.cancel_on_start else 0,
                config.max_open_orders,
                config.max_buy_balance_usdt,
                config.min_balance_usdt,
                config.stop_loss_percent,
                config.status,
                config.csv_filename
            ))

            return cursor.lastrowid

    def get_all_pairs(self) -> List[PairConfig]:
        """Получает все пары"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM pairs ORDER BY symbol")

            rows = cursor.fetchall()
            return [self._row_to_config(row) for row in rows]

    def get_pair(self, pair_id: int) -> Optional[PairConfig]:
        """Получает пару по ID"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM pairs WHERE id = ?", (pair_id,))
            row = cursor.fetchone()
            return self._row_to_config(row) if row else None

    def update_pair(self, config: PairConfig):
        """Обновляет существующую пару"""
        if not self.get_pair(config.id):
            raise ValueError(f"Pair with id {config.id} not found")

        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            cursor.execute("""
                UPDATE pairs SET
                    display_name = ?,
                    exchange = ?,
                    price_precision = ?,
                    amount_precision = ?,
                    check_interval_sec = ?,
                    mode = ?,
                    cancel_on_start = ?,
                    max_open_orders = ?,
                    max_buy_balance_usdt = ?,
                    min_balance_usdt = ?,
                    stop_loss_percent = ?,
                    status = ?,
                    csv_filename = ?,
                    total_bought_usdt = ?,
                    total_sold_usdt = ?,
                    current_pnl_usdt = ?,
                    current_pnl_percent = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (
                config.display_name,
                config.exchange,
                config.price_precision,
                config.amount_precision,
                config.check_interval_sec,
                config.mode,
                1 if config.cancel_on_start else 0,
                config.max_open_orders,
                config.max_buy_balance_usdt,
                config.min_balance_usdt,
                config.stop_loss_percent,
                config.status,
                config.csv_filename,
                config.total_bought_usdt,
                config.total_sold_usdt,
                config.current_pnl_usdt,
                config.current_pnl_percent,
                config.id
            ))

            conn.commit()

    def delete_pair(self, pair_id: int):
        """Удаляет пару и связанные CSV-файлы"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            # Получаем CSV файл для удаления
            cursor.execute("SELECT csv_filename FROM pairs WHERE id = ?", (pair_id,))
            row = cursor.fetchone()
            if row and row[0]:
                csv_path = f"data/csv_plans/{row[0]}"
                if os.path.exists(csv_path):
                    os.remove(csv_path)

            cursor.execute("DELETE FROM pairs WHERE id = ?", (pair_id,))
            conn.commit()

    def save_grid_levels(self, pair_id: int, levels: List[GridLevel]):
        """Сохраняет уровни сетки для пары (с новыми полями)"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            # Удаляем старые уровни
            cursor.execute("DELETE FROM grid_levels WHERE pair_id = ?", (pair_id,))

            for level in levels:
                cursor.execute("""
                    INSERT INTO grid_levels (
                        pair_id, level_id, buy_price, buy_amount_usdt, sell_price,
                        buy_order_id, sell_order_id, is_executed, executed_at,
                        bought_coins, status
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    pair_id,
                    level.level_id,
                    level.buy_price,
                    level.buy_amount_usdt,
                    level.sell_price,
                    level.buy_order_id,
                    level.sell_order_id,
                    1 if level.is_executed else 0,
                    level.executed_at,
                    level.bought_coins,
                    level.status
                ))

            conn.commit()

    def get_grid_levels(self, pair_id: int) -> List[GridLevel]:
        """Получает уровни сетки для пары"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()

            cursor.execute("""
                SELECT * FROM grid_levels
                WHERE pair_id = ?
                ORDER BY level_id
            """, (pair_id,))

            rows = cursor.fetchall()
            levels = []
            for row in rows:
                # Преобразуем row в dict для безопасного доступа к новым полям
                row_dict = dict(row)
                level = GridLevel(
                    level_id=row_dict['level_id'],
                    buy_price=row_dict['buy_price'],
                    buy_amount_usdt=row_dict['buy_amount_usdt'],
                    sell_price=row_dict['sell_price'],
                    buy_order_id=row_dict.get('buy_order_id'),
                    sell_order_id=row_dict.get('sell_order_id'),
                    is_executed=bool(row_dict.get('is_executed', 0)),
                    bought_coins=row_dict.get('bought_coins', 0.0),
                    status=row_dict.get('status', LevelStatus.IDLE)
                )
                if row_dict.get('executed_at'):
                    level.executed_at = datetime.fromisoformat(row_dict['executed_at'])
                levels.append(level)

            return levels

    def import_csv(self, pair_id: int, content: str, filename: str) -> bool:
        """Импортирует CSV файл с уровнями"""
        try:
            os.makedirs("data/csv_plans", exist_ok=True)
            csv_path = f"data/csv_plans/{filename}"

            with open(csv_path, 'w', encoding='utf-8') as f:
                f.write(content)

            levels = load_grid_levels(csv_path)
            if not levels:
                return False

            pair = self.get_pair(pair_id)
            if pair:
                pair.csv_filename = filename
                self.update_pair(pair)

            self.save_grid_levels(pair_id, levels)
            return True

        except Exception as e:
            print(f"Ошибка импорта CSV: {e}")
            return False

    def _row_to_config(self, row) -> PairConfig:
        """Преобразует строку из БД (sqlite3.Row) в объект PairConfig"""
        row_dict = dict(row)
        return PairConfig(
            id=row_dict['id'],
            symbol=row_dict['symbol'],
            display_name=row_dict['display_name'],
            exchange=row_dict.get('exchange', 'bybit'),
            price_precision=row_dict['price_precision'],
            amount_precision=row_dict['amount_precision'],
            check_interval_sec=row_dict['check_interval_sec'],
            mode=row_dict['mode'],
            cancel_on_start=bool(row_dict['cancel_on_start']),
            max_open_orders=row_dict['max_open_orders'],
            max_buy_balance_usdt=row_dict['max_buy_balance_usdt'],
            min_balance_usdt=row_dict['min_balance_usdt'],
            stop_loss_percent=row_dict['stop_loss_percent'],
            status=row_dict['status'],
            csv_filename=row_dict['csv_filename'],
            total_bought_usdt=row_dict['total_bought_usdt'],
            total_sold_usdt=row_dict['total_sold_usdt'],
            current_pnl_usdt=row_dict['current_pnl_usdt'],
            current_pnl_percent=row_dict['current_pnl_percent']
        )