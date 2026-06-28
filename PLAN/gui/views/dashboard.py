# gui/views/dashboard.py

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QGroupBox, QGridLayout, QPushButton, QTableWidget,
    QTableWidgetItem, QHeaderView
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QBrush

class DashboardView(QWidget):
    """Виджет дашборда"""
    
    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout()
        
        # Верхняя панель с балансом
        balance_group = QGroupBox("Баланс")
        balance_layout = QGridLayout()
        
        self.total_balance_label = QLabel("0.00 USDT")
        self.total_balance_label.setStyleSheet("font-size: 24px; font-weight: bold;")
        balance_layout.addWidget(self.total_balance_label, 0, 0)
        
        balance_group.setLayout(balance_layout)
        layout.addWidget(balance_group)
        
        # Таблица активных пар
        pairs_group = QGroupBox("Активные пары")
        pairs_layout = QVBoxLayout()
        
        self.pairs_table = QTableWidget()
        self.pairs_table.setColumnCount(4)
        self.pairs_table.setHorizontalHeaderLabels([
            "Пара", "Статус", "Баланс", "PnL"
        ])
        self.pairs_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        pairs_layout.addWidget(self.pairs_table)
        
        pairs_group.setLayout(pairs_layout)
        layout.addWidget(pairs_group)
        
        self.setLayout(layout)
    
    def update_balance(self, balance: dict):
        """Обновляет баланс"""
        total = balance.get('total', {}).get('USDT', 0)
        self.total_balance_label.setText(f"{total:.2f} USDT")
    
    def update_pairs(self, pairs: list):
        """Обновляет список активных пар"""
        self.pairs_table.setRowCount(len(pairs))
        for i, pair in enumerate(pairs):
            self.pairs_table.setItem(i, 0, QTableWidgetItem(pair.display_name))
            
            status_item = QTableWidgetItem("🟢 Активен")
            status_item.setBackground(QBrush(QColor("#4CAF50")))
            status_item.setForeground(QBrush(Qt.GlobalColor.white))
            self.pairs_table.setItem(i, 1, status_item)
            
            self.pairs_table.setItem(i, 2, QTableWidgetItem("0.00 USDT"))
            self.pairs_table.setItem(i, 3, QTableWidgetItem("0.00 USDT"))