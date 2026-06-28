# services/pair_manager.py

import sqlite3
import os
from datetime import datetime
from typing import List, Optional
from modules.pair import PairConfig, PairStatus, GridLevel
from utils.csv_parser import load_grid_levels, save_grid_levels

class PairManager:
    """Управление парами через БД"""
    
    def __init__(self, db_path: str = "data/bot_state.db"):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        """Создает таблицы"""
        os.makedirs("data", exist_ok=True)
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Таблица пар
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS pairs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT UNIQUE NOT NULL,
                    display_name TEXT NOT NULL,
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
            
            # Таблица уровней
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
            
            conn.commit()
    
    def add_pair(self, config: PairConfig) -> int:
        """Добавляет новую пару"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT OR REPLACE INTO pairs (
                    symbol, display_name, price_precision, amount_precision,
                    check_interval_sec, mode, cancel_on_start,
                    max_open_orders, max_buy_balance_usdt, min_balance_usdt,
                    stop_loss_percent, status, csv_filename
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                config.symbol,
                config.display_name or config.symbol,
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
        if not self.get_pair(config.id):
            raise ValueError(f"Pair with id {config.id} not found")
        """Обновляет пару"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            cursor.execute("""
                UPDATE pairs SET
                    display_name = ?,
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
        """Удаляет пару"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Получаем CSV файл
            cursor.execute("SELECT csv_filename FROM pairs WHERE id = ?", (pair_id,))
            row = cursor.fetchone()
            if row and row[0]:
                csv_path = f"data/csv_plans/{row[0]}"
                if os.path.exists(csv_path):
                    os.remove(csv_path)
            
            cursor.execute("DELETE FROM pairs WHERE id = ?", (pair_id,))
            conn.commit()
    
    def save_grid_levels(self, pair_id: int, levels: List[GridLevel]):
        """Сохраняет уровни сетки"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            cursor.execute("DELETE FROM grid_levels WHERE pair_id = ?", (pair_id,))
            
            for level in levels:
                cursor.execute("""
                    INSERT INTO grid_levels (
                        pair_id, level_id, buy_price, buy_amount_usdt,
                        sell_price, buy_order_id, sell_order_id,
                        is_executed, executed_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    pair_id,
                    level.level_id,
                    level.buy_price,
                    level.buy_amount_usdt,
                    level.sell_price,
                    level.buy_order_id,
                    level.sell_order_id,
                    1 if level.is_executed else 0,
                    level.executed_at
                ))
            
            conn.commit()
    
    def get_grid_levels(self, pair_id: int) -> List[GridLevel]:
        """Получает уровни сетки"""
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
                level = GridLevel(
                    level_id=row['level_id'],
                    buy_price=row['buy_price'],
                    buy_amount_usdt=row['buy_amount_usdt'],
                    sell_price=row['sell_price'],
                    buy_order_id=row['buy_order_id'],
                    sell_order_id=row['sell_order_id'],
                    is_executed=bool(row['is_executed'])
                )
                if row['executed_at']:
                    level.executed_at = datetime.fromisoformat(row['executed_at'])
                levels.append(level)
            
            return levels
    
    def import_csv(self, pair_id: int, content: str, filename: str) -> bool:
        """Импортирует CSV файл"""
        try:
            # Сохраняем CSV
            os.makedirs("data/csv_plans", exist_ok=True)
            csv_path = f"data/csv_plans/{filename}"
            
            with open(csv_path, 'w', encoding='utf-8') as f:
                f.write(content)
            
            # Загружаем уровни
            levels = load_grid_levels(csv_path)
            if not levels:
                return False
            
            # Обновляем пару
            pair = self.get_pair(pair_id)
            if pair:
                pair.csv_filename = filename
                self.update_pair(pair)
            
            # Сохраняем уровни
            self.save_grid_levels(pair_id, levels)
            
            return True
            
        except Exception as e:
            print(f"Ошибка импорта CSV: {e}")
            return False
    
    def _row_to_config(self, row) -> PairConfig:
        """Преобразует строку БД в объект"""
        return PairConfig(
            id=row['id'],
            symbol=row['symbol'],
            display_name=row['display_name'],
            price_precision=row['price_precision'],
            amount_precision=row['amount_precision'],
            check_interval_sec=row['check_interval_sec'],
            mode=row['mode'],
            cancel_on_start=bool(row['cancel_on_start']),
            max_open_orders=row['max_open_orders'],
            max_buy_balance_usdt=row['max_buy_balance_usdt'],
            min_balance_usdt=row['min_balance_usdt'],
            stop_loss_percent=row['stop_loss_percent'],
            status=row['status'],
            csv_filename=row['csv_filename'],
            total_bought_usdt=row['total_bought_usdt'],
            total_sold_usdt=row['total_sold_usdt'],
            current_pnl_usdt=row['current_pnl_usdt'],
            current_pnl_percent=row['current_pnl_percent']
        )