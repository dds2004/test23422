# gui/main_window.py

from PyQt6.QtWidgets import (
    QMainWindow, QTabWidget, QStatusBar,
    QWidget, QVBoxLayout, QLabel
)
from PyQt6.QtCore import Qt

from services.pair_manager import PairManager
from gui.views.pair_manager_view import PairManagerView
# ↓↓↓ НОВЫЙ ИМПОРТ - ДОБАВЛЯЕМ ЭТУ СТРОКУ ↓↓↓
from gui.views.backtest_view import BacktestView
# ↑↑↑ НОВЫЙ ИМПОРТ - ДОБАВЛЯЕМ ЭТУ СТРОКУ ↑↑↑


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        
        # Создаем менеджер пар
        self.pair_manager = PairManager()
        
        self.init_ui()
    
    def init_ui(self):
        self.setWindowTitle("Bybit Spot Grid Bot")
        self.setGeometry(100, 100, 1200, 800)
        
        # Центральный виджет с вкладками
        tabs = QTabWidget()
        
        # ============================================
        # Вкладка 1: "Пары" (БЫЛА)
        # ============================================
        self.pair_view = PairManagerView(self.pair_manager)
        tabs.addTab(self.pair_view, "📊 Пары")
        
        # ============================================
        # Вкладка 2: "Бэктест" (НОВАЯ) - ВСТАВЛЯЕМ ЭТОТ БЛОК
        # ============================================
        self.backtest_view = BacktestView(self.pair_manager)
        tabs.addTab(self.backtest_view, "🧪 Бэктест")
        # ============================================
        
        # ============================================
        # Вкладка 3: "Статистика" (БЫЛА)
        # ============================================
        stats_widget = QWidget()
        stats_layout = QVBoxLayout()
        stats_layout.addWidget(QLabel("📈 Статистика (в разработке)"))
        stats_widget.setLayout(stats_layout)
        tabs.addTab(stats_widget, "📈 Статистика")
        
        self.setCentralWidget(tabs)
        
        # Статус бар
        self.statusBar = QStatusBar()
        self.setStatusBar(self.statusBar)
        self.statusBar.showMessage("✅ Готов к работе")