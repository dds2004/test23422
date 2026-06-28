# gui/views/orders_view.py

from PyQt6.QtWidgets import QWidget, QVBoxLayout, QTableWidget, QTableWidgetItem, QHeaderView
from PyQt6.QtCore import Qt

class OrdersView(QWidget):
    """Виджет с таблицей ордеров"""
    
    def __init__(self):
        super().__init__()
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout()
        
        self.orders_table = QTableWidget()
        self.orders_table.setColumnCount(6)
        self.orders_table.setHorizontalHeaderLabels([
            "Время", "Пара", "Тип", "Цена", "Количество", "Статус"
        ])
        self.orders_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.orders_table)
        
        self.setLayout(layout)
    
    def update_orders(self, orders: list):
        """Обновляет таблицу ордеров"""
        self.orders_table.setRowCount(len(orders))
        for i, order in enumerate(orders):
            self.orders_table.setItem(i, 0, QTableWidgetItem(str(order.get('timestamp', ''))))
            self.orders_table.setItem(i, 1, QTableWidgetItem(order.get('symbol', '')))
            self.orders_table.setItem(i, 2, QTableWidgetItem(order.get('side', '')))
            self.orders_table.setItem(i, 3, QTableWidgetItem(str(order.get('price', 0))))
            self.orders_table.setItem(i, 4, QTableWidgetItem(str(order.get('amount', 0))))
            self.orders_table.setItem(i, 5, QTableWidgetItem(order.get('status', '')))