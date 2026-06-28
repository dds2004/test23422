# utils/validators.py

import re
from typing import Tuple

def validate_symbol(symbol: str) -> bool:
    """Проверяет корректность символа"""
    pattern = r'^[A-Z]{2,10}/[A-Z]{2,10}$'
    return bool(re.match(pattern, symbol))

def validate_price(price: float, min_price: float = 0.0001) -> Tuple[bool, str]:
    """Проверяет корректность цены"""
    if price <= 0:
        return False, "Цена должна быть положительной"
    if price < min_price:
        return False, f"Цена слишком мала (мин: {min_price})"
    return True, "OK"

def validate_amount(amount: float, min_amount: float = 0.0001) -> Tuple[bool, str]:
    """Проверяет корректность количества"""
    if amount <= 0:
        return False, "Количество должно быть положительным"
    if amount < min_amount:
        return False, f"Количество слишком мало (мин: {min_amount})"
    return True, "OK"

def round_price(price: float, precision: int = 2) -> float:
    """Округляет цену до указанной точности"""
    return round(price, precision)

def round_amount(amount: float, precision: int = 5) -> float:
    """Округляет количество до указанной точности"""
    return round(amount, precision)

def validate_grid_levels(levels: list) -> Tuple[bool, str]:
    """Проверяет корректность уровней сетки"""
    if not levels:
        return False, "Нет уровней"
    
    if len(levels) < 2:
        return False, "Нужно минимум 2 уровня"
    
    # Проверяем, что цены упорядочены
    buy_prices = [l.buy_price for l in levels]
    if buy_prices != sorted(buy_prices):
        return False, "Цены покупки должны быть отсортированы"
    
    return True, "OK"