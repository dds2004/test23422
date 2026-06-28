# services/backtester.py

import pandas as pd
import numpy as np
from typing import List, Dict, Tuple, Optional
from datetime import datetime
from modules.pair import GridLevel  # исправлен импорт
from utils.csv_parser import load_grid_levels

class Backtester:
    """Бэктестер для GRID стратегии с множественными позициями и независимым закрытием"""

    def __init__(self, initial_balance: float = 1000.0):
        self.initial_balance = initial_balance
        self.balance = initial_balance
        self.total_coins = 0.0  # общее количество монет во всех открытых позициях
        self.open_positions = []  # список позиций: {buy_price, amount_coins, sell_price}
        self.trades = []
        self.total_trades = 0
        self.win_trades = 0
        self.loss_trades = 0

    def run_backtest(
        self,
        levels: List[GridLevel],
        df: pd.DataFrame,
        fee: float = 0.001
    ) -> Dict:
        # Сброс состояния
        self.balance = self.initial_balance
        self.total_coins = 0.0
        self.open_positions = []
        self.trades = []
        self.total_trades = 0
        self.win_trades = 0
        self.loss_trades = 0

        # Сортируем уровни по цене покупки (от низкой к высокой)
        sorted_levels = sorted(levels, key=lambda x: x.buy_price)
        # Преобразуем в словари для быстрого доступа
        levels_map = {level.buy_price: level for level in sorted_levels}
        sell_prices = {level.buy_price: level.sell_price for level in sorted_levels}

        # Для отслеживания, какие уровни уже использованы в текущей свече (чтобы не купить дважды на одном уровне за одну свечу)
        used_buy_prices_in_current_candle = set()

        results = []

        print(f"🚀 Запуск бэктеста с балансом: {self.initial_balance:.2f} USDT")
        print(f"📊 Уровней в сетке: {len(levels)}")
        print(f"📈 Свечей: {len(df)}")
        print("-" * 50)

        for idx, row in df.iterrows():
            close_price = row['Close']
            low = row['Low']
            high = row['High']

            # --- ШАГ 1: Продажи (закрытие позиций) ---
            # Список позиций для удаления (чтобы не изменять список во время итерации)
            positions_to_close = []
            for pos in self.open_positions:
                sell_price = pos['sell_price']
                if low <= sell_price <= high:
                    # Закрываем эту позицию
                    amount_coins = pos['amount_coins']
                    sell_usdt = amount_coins * sell_price * (1 - fee)
                    self.balance += sell_usdt
                    self.total_coins -= amount_coins

                    # Расчёт PnL для этой позиции
                    buy_price = pos['buy_price']
                    pnl = sell_usdt - (amount_coins * buy_price)  # комиссия уже учтена в sell_usdt

                    self.trades.append({
                        'timestamp': idx,
                        'type': 'SELL',
                        'price': sell_price,
                        'amount_coins': amount_coins,
                        'sell_usdt': sell_usdt,
                        'balance': self.balance,
                        'coins': self.total_coins,
                        'pnl': pnl,
                        'buy_price': buy_price
                    })

                    print(f"🔴 Продажа: {amount_coins:.4f} монет по {sell_price:.6f} (баланс: {self.balance:.2f} USDT, PnL: {pnl:.2f} USDT)")

                    positions_to_close.append(pos)
                    self.total_trades += 1
                    if pnl > 0:
                        self.win_trades += 1
                    else:
                        self.loss_trades += 1

            # Удаляем закрытые позиции
            for pos in positions_to_close:
                self.open_positions.remove(pos)

            # --- ШАГ 2: Покупки (открытие новых позиций) ---
            # Проверяем все уровни покупки, которые пересекает свеча
            for buy_price, level in levels_map.items():
                # Проверяем, не использовали ли мы этот уровень уже в текущей свече
                if buy_price in used_buy_prices_in_current_candle:
                    continue
                # Проверяем, нет ли уже открытой позиции с такой же ценой покупки
                if any(pos['buy_price'] == buy_price for pos in self.open_positions):
                    continue
                # Если цена коснулась уровня
                if low <= buy_price <= high:
                    amount_usdt = level.buy_amount_usdt
                    if self.balance >= amount_usdt:
                        # Покупаем
                        amount_coins = (amount_usdt / buy_price) * (1 - fee)
                        self.balance -= amount_usdt
                        self.total_coins += amount_coins

                        # Создаём позицию
                        position = {
                            'buy_price': buy_price,
                            'amount_coins': amount_coins,
                            'sell_price': sell_prices[buy_price]
                        }
                        self.open_positions.append(position)

                        self.trades.append({
                            'timestamp': idx,
                            'type': 'BUY',
                            'price': buy_price,
                            'amount_usdt': amount_usdt,
                            'amount_coins': amount_coins,
                            'balance': self.balance,
                            'coins': self.total_coins
                        })

                        print(f"🟢 Покупка: {amount_coins:.4f} монет по {buy_price:.6f} (баланс: {self.balance:.2f} USDT)")

                        used_buy_prices_in_current_candle.add(buy_price)

            # Сохраняем состояние
            results.append({
                'timestamp': idx,
                'price': close_price,
                'balance': self.balance,
                'coins': self.total_coins,
                'total_value': self.balance + self.total_coins * close_price,
                'open_positions': len(self.open_positions)
            })

            # Очищаем множество использованных уровней для следующей свечи
            used_buy_prices_in_current_candle.clear()

        # --- Закрытие всех оставшихся позиций по последней цене ---
        if self.open_positions and len(df) > 0:
            last_price = df.iloc[-1]['Close']
            for pos in self.open_positions:
                amount_coins = pos['amount_coins']
                sell_usdt = amount_coins * last_price * (1 - fee)
                self.balance += sell_usdt
                self.total_coins -= amount_coins

                buy_price = pos['buy_price']
                pnl = sell_usdt - (amount_coins * buy_price)

                self.trades.append({
                    'timestamp': df.index[-1],
                    'type': 'CLOSE',
                    'price': last_price,
                    'amount_coins': amount_coins,
                    'sell_usdt': sell_usdt,
                    'balance': self.balance,
                    'coins': self.total_coins,
                    'pnl': pnl,
                    'buy_price': buy_price
                })

                print(f"📌 Закрытие позиции: {amount_coins:.4f} монет по {last_price:.6f} (PnL: {pnl:.2f} USDT)")
                self.total_trades += 1
                if pnl > 0:
                    self.win_trades += 1
                else:
                    self.loss_trades += 1

            self.open_positions.clear()

        # --- Расчёт статистики ---
        stats = self._calculate_statistics(results)

        print("-" * 50)
        print(f"✅ Бэктест завершен!")
        print(f"💰 Начальный баланс: {self.initial_balance:.2f} USDT")
        print(f"💰 Итоговый баланс: {stats['final_balance']:.2f} USDT")
        print(f"📈 Прибыль: {stats['total_pnl']:.2f} USDT ({stats['total_pnl_percent']:.2f}%)")
        print(f"📊 Сделок: {stats['total_trades']}")
        print(f"✅ Успешных: {stats['win_trades']} ({stats['win_rate']*100:.1f}%)")
        print(f"❌ В Просадке: {stats['loss_trades']}")
        print(f"📉 Макс. просадка: {stats['max_drawdown']:.2f}%")
        return stats

    def _calculate_statistics(self, results: List[Dict]) -> Dict:
        """Рассчитывает расширенную статистику с начальным балансом"""
        if not results:
            return {
                'initial_balance': self.initial_balance,
                'final_balance': self.initial_balance,
                'total_pnl': 0.0,
                'total_pnl_percent': 0.0,
                'total_trades': 0,
                'win_trades': 0,
                'loss_trades': 0,
                'win_rate': 0.0,
                'max_balance': self.initial_balance,
                'min_balance': self.initial_balance,
                'max_drawdown': 0.0
            }

        final_balance = results[-1]['total_value']
        total_pnl = final_balance - self.initial_balance
        total_pnl_percent = (total_pnl / self.initial_balance) * 100

        total_trades = self.total_trades
        win_trades = self.win_trades
        loss_trades = self.loss_trades
        win_rate = win_trades / total_trades if total_trades > 0 else 0.0

        balances = [r['total_value'] for r in results if 'total_value' in r]
        max_balance = max(balances) if balances else self.initial_balance
        min_balance = min(balances) if balances else self.initial_balance

        # Максимальная просадка
        peak = balances[0] if balances else self.initial_balance
        max_drawdown = 0.0
        for val in balances:
            if val > peak:
                peak = val
            drawdown = (peak - val) / peak * 100 if peak > 0 else 0
            if drawdown > max_drawdown:
                max_drawdown = drawdown

        return {
            'initial_balance': self.initial_balance,
            'final_balance': final_balance,
            'total_pnl': total_pnl,
            'total_pnl_percent': total_pnl_percent,
            'total_trades': total_trades,
            'win_trades': win_trades,
            'loss_trades': loss_trades,
            'win_rate': win_rate,
            'max_balance': max_balance,
            'min_balance': min_balance,
            'max_drawdown': max_drawdown
        }

    def generate_report(self, stats: Dict) -> str:
        """Генерирует текстовый отчёт с указанием валюты"""
        report = f"""
╔═══════════════════════════════════════════════════════════════╗
║                     📊 ОТЧЕТ БЭКТЕСТА                        ║
╠═══════════════════════════════════════════════════════════════╣
║ Начальный баланс:    {stats.get('initial_balance', self.initial_balance):>10.2f} USDT ║
║ Конечный баланс:     {stats['final_balance']:>10.2f} USDT      ║
║ Прибыль/Убыток:      {stats['total_pnl']:>10.2f} USDT         ║
║ Доходность:          {stats['total_pnl_percent']:>10.2f}%        ║
╠═══════════════════════════════════════════════════════════════╣
║ Всего сделок:        {stats['total_trades']:>10}              ║
║ Успешных:            {stats['win_trades']:>10} ({stats['win_rate']*100:>5.1f}%)    ║
║ Убыточных:           {stats['loss_trades']:>10}              ║
║ Max баланс:          {stats['max_balance']:>10.2f} USDT      ║
║ Min баланс:          {stats['min_balance']:>10.2f} USDT      ║
║ Макс. просадка:      {stats['max_drawdown']:>10.2f}%         ║
╚═══════════════════════════════════════════════════════════════╝
"""
        return report