# infrastructure/database.py

import sqlite3
from typing import List, Dict, Any, Optional
from contextlib import contextmanager

class Database:
    """Обёртка для работы с SQLite"""
    
    def __init__(self, db_path: str = "data/bot_state.db"):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        """Создаёт таблицы при первом запуске"""
        with self.get_connection() as conn:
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
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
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
            
            # Таблица сделок
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS trades (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    pair_id INTEGER NOT NULL,
                    symbol TEXT NOT NULL,
                    side TEXT NOT NULL,
                    price REAL NOT NULL,
                    amount REAL NOT NULL,
                    fee REAL DEFAULT 0,
                    order_id TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (pair_id) REFERENCES pairs (id) ON DELETE CASCADE
                )
            """)
            
            conn.commit()
    
    @contextmanager
    def get_connection(self):
        """Контекстный менеджер для подключения к БД"""
        conn = sqlite3.connect(self.db_path)
        try:
            yield conn
        finally:
            conn.close()