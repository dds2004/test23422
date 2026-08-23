# gui/main_window.py
from PyQt6.QtWidgets import QMainWindow, QTabWidget, QStatusBar, QMessageBox
from PyQt6.QtCore import Qt

from services.pair_manager import PairManager
from gui.views.pair_manager_view import PairManagerView
from gui.views.backtest_view import BacktestView
from gui.views.settings_view import SettingsView
from gui.views.dashboard import DashboardView
from gui.views.logs_view import LogsView
from gui.styles import get_theme
from gui.controllers import BotController

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.controller = BotController()
        self.pair_manager = PairManager()
        self.init_ui()
        self.apply_theme()
        
        # Подключаем сигналы контроллера
        self.controller.log_message.connect(self.logs_view.add_log)
        self.controller.balance_updated.connect(self.dashboard_view.update_balance)
        self.controller.status_changed.connect(self.pair_view.update_pair_status)
        self.controller.theme_changed.connect(self.on_theme_changed)

    def init_ui(self):
        self.setWindowTitle("Crypto Grid Bot")
        self.setGeometry(100, 100, 1200, 800)
        
        tabs = QTabWidget()
        
        # 1. Пары
        self.pair_view = PairManagerView(self.pair_manager, self.controller)
        tabs.addTab(self.pair_view, "📊 Пары")
        
        # 2. Бэктест
        self.backtest_view = BacktestView(self.pair_manager, self.controller)
        tabs.addTab(self.backtest_view, "🧪 Бэктест")
        
        # 3. Статистика
        self.dashboard_view = DashboardView(self.controller)
        tabs.addTab(self.dashboard_view, "📈 Статистика")
        
        # 4. Настройки
        self.settings_view = SettingsView(self.controller)
        tabs.addTab(self.settings_view, "⚙️ Настройки")
        
        # 5. Логи
        self.logs_view = LogsView()
        tabs.addTab(self.logs_view, "📋 Логи")
        
        self.setCentralWidget(tabs)
        
        # Статус бар
        self.statusBar = QStatusBar()
        self.setStatusBar(self.statusBar)
        self.statusBar.showMessage("✅ Готов к работе")

    def apply_theme(self):
        theme_name = self.controller.settings.get('gui.theme', 'dark')
        style = get_theme(theme_name)
        self.setStyleSheet(style)

    def on_theme_changed(self, theme_name: str):
        self.apply_theme()