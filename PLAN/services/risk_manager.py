# services/risk_manager.py

from modules.pair import PairConfig

class RiskManager:
    """Минимальный риск-менеджер для спотовой торговли (без реальных рисков)"""
    
    def __init__(self, config: dict = None):
        self.config = config or {}
        self.max_position_size = self.config.get('max_position_size', 10000.0)
    
    def check_order_allowed(self, pair_config: PairConfig, amount_usdt: float) -> bool:
        """
        Проверяет, разрешена ли сделка.
        В споте все суммы контролируются CSV, поэтому разрешаем всё.
        """
        return True
    
    def check_balance(self, balance: float, min_balance: float = 0) -> bool:
        """Проверяет баланс — всегда разрешаем"""
        return True
    
    def calculate_position_size(self, balance: float, risk_percent: float) -> float:
        """Возвращает размер позиции (для совместимости)"""
        return balance * (risk_percent / 100)