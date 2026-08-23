# gui/views/dashboard.py

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QGroupBox, QGridLayout, QTableWidget, QTableWidgetItem, QHeaderView
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QColor, QBrush


class DashboardView(QWidget):
    """Виджет дашборда с отображением балансов, PnL и комиссий."""

    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        self.init_ui()
        self.update_balances()

    def init_ui(self):
        layout = QVBoxLayout()

        # Общий баланс
        self.total_balance_label = QLabel("Общий баланс: 0.00 USDT")
        self.total_balance_label.setStyleSheet("font-size: 18px; font-weight: bold;")
        layout.addWidget(self.total_balance_label)

        # Таблица балансов по биржам
        self.balance_table = QTableWidget()
        self.balance_table.setColumnCount(3)
        self.balance_table.setHorizontalHeaderLabels(["Биржа", "USDT", "BTC"])
        self.balance_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.balance_table)

        # Группа комиссий
        fees_group = QGroupBox("Комиссии")
        fees_layout = QHBoxLayout()
        self.fees_label = QLabel("Всего комиссий: 0.0000 USDT")
        fees_layout.addWidget(self.fees_label)
        fees_group.setLayout(fees_layout)
        layout.addWidget(fees_group)

        # Таблица PnL по биржам
        self.pnl_table = QTableWidget()
        self.pnl_table.setColumnCount(3)
        self.pnl_table.setHorizontalHeaderLabels(["Биржа", "PnL (USDT)", "PnL %"])
        self.pnl_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.pnl_table)

        self.setLayout(layout)

        # Таймер обновления (каждые 10 секунд)
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_balances)
        self.timer.start(10000)

    def update_balances(self, balances: dict = None):
        """Обновляет балансы и комиссии."""
        if balances is None:
            balances = self.controller.get_balances()

        # Обновляем таблицу балансов
        self.balance_table.setRowCount(len(balances))
        total_usdt = 0.0
        row = 0
        for ex, data in balances.items():
            total_usdt += data.get('total', {}).get('USDT', 0)
            self.balance_table.setItem(row, 0, QTableWidgetItem(ex.upper()))
            self.balance_table.setItem(row, 1, QTableWidgetItem(f"{data.get('total', {}).get('USDT', 0):.2f}"))
            self.balance_table.setItem(row, 2, QTableWidgetItem(f"{data.get('total', {}).get('BTC', 0):.6f}"))
            row += 1
        self.total_balance_label.setText(f"Общий баланс: {total_usdt:.2f} USDT")

        # Обновляем комиссии (если есть TradingService)
        if self.controller.trading_service:
            fees = self.controller.trading_service.get_fees()
            self.fees_label.setText(f"Всего комиссий: {fees['total']:.4f} USDT")

    def update_balance(self, data: dict):
        """Обновляет баланс после сигнала от контроллера."""
        self.update_balances(self.controller.get_balances())