# gui/views/trading_control.py

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QGroupBox, QFormLayout, QLabel, QComboBox,
    QMessageBox
)
from PyQt6.QtCore import pyqtSignal

class TradingControlView(QWidget):
    """Виджет управления торговлей"""
    
    start_signal = pyqtSignal(int)
    stop_signal = pyqtSignal(int)
    
    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout()
        
        # Выбор пары
        pair_group = QGroupBox("Управление парой")
        pair_layout = QFormLayout()
        
        self.pair_combo = QComboBox()
        pair_layout.addRow("Пара:", self.pair_combo)
        
        pair_group.setLayout(pair_layout)
        layout.addWidget(pair_group)
        
        # Кнопки управления
        btn_layout = QHBoxLayout()
        
        self.btn_start = QPushButton("▶️ Запустить")
        self.btn_start.clicked.connect(self.start_trading)
        self.btn_start.setStyleSheet("background-color: #4CAF50; color: white; font-weight: bold;")
        btn_layout.addWidget(self.btn_start)
        
        self.btn_stop = QPushButton("⏹️ Остановить")
        self.btn_stop.clicked.connect(self.stop_trading)
        self.btn_stop.setStyleSheet("background-color: #f44336; color: white; font-weight: bold;")
        btn_layout.addWidget(self.btn_stop)
        
        btn_layout.addStretch()
        layout.addLayout(btn_layout)
        
        self.setLayout(layout)
        self.load_pairs()
    
    def load_pairs(self):
        """Загружает список пар"""
        pairs = self.controller.pair_manager.get_all_pairs()
        self.pair_combo.clear()
        for pair in pairs:
            self.pair_combo.addItem(pair.display_name, pair.id)
    
    def start_trading(self):
        """Запускает торговлю"""
        pair_id = self.pair_combo.currentData()
        if not pair_id:
            QMessageBox.warning(self, "Ошибка", "Выберите пару")
            return
        
        self.start_signal.emit(pair_id)
    
    def stop_trading(self):
        """Останавливает торговлю"""
        pair_id = self.pair_combo.currentData()
        if not pair_id:
            QMessageBox.warning(self, "Ошибка", "Выберите пару")
            return
        
        self.stop_signal.emit(pair_id)