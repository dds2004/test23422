# gui/views/pair_manager_view.py
import os
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView,
    QDialog, QFormLayout, QLineEdit, QSpinBox,
    QDoubleSpinBox, QComboBox, QMessageBox,
    QFileDialog, QGroupBox, QLabel, QCheckBox
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QBrush

from models.pair import PairConfig, PairStatus, GridLevel
from services.pair_manager import PairManager
from gui.controllers import BotController

class PairManagerView(QWidget):
    def __init__(self, pair_manager: PairManager, controller: BotController):
        super().__init__()
        self.pair_manager = pair_manager
        self.controller = controller
        self.current_pair_id = None
        
        self.init_ui()
        self.load_pairs()

    def init_ui(self):
        layout = QVBoxLayout()
        
        # Кнопки
        btn_layout = QHBoxLayout()
        self.btn_add = QPushButton("➕ Добавить пару")
        self.btn_add.clicked.connect(self.add_pair)
        btn_layout.addWidget(self.btn_add)
        
        self.btn_edit = QPushButton("✏️ Редактировать")
        self.btn_edit.clicked.connect(self.edit_pair)
        btn_layout.addWidget(self.btn_edit)
        
        self.btn_delete = QPushButton("🗑️ Удалить")
        self.btn_delete.clicked.connect(self.delete_pair)
        btn_layout.addWidget(self.btn_delete)
        
        self.btn_csv = QPushButton("📥 Загрузить CSV")
        self.btn_csv.clicked.connect(self.import_csv)
        btn_layout.addWidget(self.btn_csv)
        
        self.btn_start = QPushButton("▶️ Запустить")
        self.btn_start.clicked.connect(self.start_pair)
        self.btn_start.setStyleSheet("background-color: #4CAF50; color: white;")
        btn_layout.addWidget(self.btn_start)
        
        self.btn_stop = QPushButton("⏹️ Остановить")
        self.btn_stop.clicked.connect(self.stop_pair)
        self.btn_stop.setStyleSheet("background-color: #f44336; color: white;")
        btn_layout.addWidget(self.btn_stop)
        
        btn_layout.addStretch()
        layout.addLayout(btn_layout)
        
        # Таблица с колонкой "Биржа"
        self.table = QTableWidget()
        self.table.setColumnCount(7)  # добавили колонку
        self.table.setHorizontalHeaderLabels([
            "ID", "Пара", "Биржа", "Статус", "Цена", "Объем", "CSV"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.itemSelectionChanged.connect(self.on_pair_selected)
        layout.addWidget(self.table)
        
        # Информация
        self.info_group = QGroupBox("Информация о паре")
        info_layout = QFormLayout()
        self.lbl_symbol = QLabel("-")
        self.lbl_status = QLabel("-")
        self.lbl_exchange = QLabel("-")   # добавили
        self.lbl_csv = QLabel("-")
        self.lbl_levels = QLabel("-")
        
        info_layout.addRow("Символ:", self.lbl_symbol)
        info_layout.addRow("Статус:", self.lbl_status)
        info_layout.addRow("Биржа:", self.lbl_exchange)
        info_layout.addRow("CSV:", self.lbl_csv)
        info_layout.addRow("Уровней:", self.lbl_levels)
        
        self.info_group.setLayout(info_layout)
        layout.addWidget(self.info_group)
        
        self.setLayout(layout)

    def load_pairs(self):
        pairs = self.pair_manager.get_all_pairs()
        self.table.setRowCount(len(pairs))
        for i, pair in enumerate(pairs):
            self.table.setItem(i, 0, QTableWidgetItem(str(pair.id)))
            self.table.setItem(i, 1, QTableWidgetItem(pair.display_name))
            self.table.setItem(i, 2, QTableWidgetItem(pair.exchange.upper()))  # биржа
            
            status_item = QTableWidgetItem(pair.status)
            if pair.status == "active":
                status_item.setBackground(QBrush(QColor("#4CAF50")))
                status_item.setForeground(QBrush(Qt.GlobalColor.white))
            elif pair.status == "error":
                status_item.setBackground(QBrush(QColor("#f44336")))
                status_item.setForeground(QBrush(Qt.GlobalColor.white))
            self.table.setItem(i, 3, status_item)
            
            self.table.setItem(i, 4, QTableWidgetItem(str(pair.price_precision)))
            self.table.setItem(i, 5, QTableWidgetItem(str(pair.amount_precision)))
            self.table.setItem(i, 6, QTableWidgetItem(pair.csv_filename or "Нет"))

    def on_pair_selected(self):
        selected = self.table.selectedItems()
        if not selected:
            return
        row = selected[0].row()
        pair_id = int(self.table.item(row, 0).text())
        self.current_pair_id = pair_id
        pair = self.pair_manager.get_pair(pair_id)
        if pair:
            self.lbl_symbol.setText(pair.symbol)
            self.lbl_status.setText(pair.status)
            self.lbl_exchange.setText(pair.exchange.upper())
            self.lbl_csv.setText(pair.csv_filename or "Не загружен")
            levels = self.pair_manager.get_grid_levels(pair_id)
            self.lbl_levels.setText(str(len(levels)))

    def add_pair(self):
        dialog = PairConfigDialog(self, exchange_default=self.controller.settings.get('exchange.default', 'bybit'))
        if dialog.exec() == QDialog.DialogCode.Accepted:
            config = dialog.get_config()
            self.pair_manager.add_pair(config)
            self.load_pairs()
            QMessageBox.information(self, "Успех", f"Пара {config.display_name} добавлена!")

    def edit_pair(self):
        if not self.current_pair_id:
            QMessageBox.warning(self, "Ошибка", "Выберите пару")
            return
        pair = self.pair_manager.get_pair(self.current_pair_id)
        if not pair:
            return
        dialog = PairConfigDialog(self, config=pair)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            config = dialog.get_config()
            config.id = pair.id
            self.pair_manager.update_pair(config)
            self.load_pairs()
            QMessageBox.information(self, "Успех", "Настройки обновлены!")

    def delete_pair(self):
        if not self.current_pair_id:
            QMessageBox.warning(self, "Ошибка", "Выберите пару")
            return
        reply = QMessageBox.question(
            self, "Подтверждение",
            "Удалить пару и все данные?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.pair_manager.delete_pair(self.current_pair_id)
            self.current_pair_id = None
            self.load_pairs()
            QMessageBox.information(self, "Успех", "Пара удалена!")

    def import_csv(self):
        if not self.current_pair_id:
            QMessageBox.warning(self, "Ошибка", "Выберите пару")
            return
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Выберите CSV файл", "", "CSV Files (*.csv)"
        )
        if not file_path:
            return
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            filename = os.path.basename(file_path)
            success = self.pair_manager.import_csv(self.current_pair_id, content, filename)
            if success:
                QMessageBox.information(self, "Успех", "CSV загружен!")
                self.load_pairs()
            else:
                QMessageBox.critical(self, "Ошибка", "Не удалось загрузить CSV")
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))

    def start_pair(self):
        if not self.current_pair_id:
            QMessageBox.warning(self, "Ошибка", "Выберите пару")
            return
        pair = self.pair_manager.get_pair(self.current_pair_id)
        if not pair:
            return
        if not pair.csv_filename:
            QMessageBox.warning(self, "Ошибка", "Сначала загрузите CSV")
            return
        # Проверяем, есть ли клиент для биржи
        if pair.exchange.lower() not in self.controller.clients:
            QMessageBox.warning(self, "Ошибка", f"Нет API-ключей для биржи {pair.exchange}")
            return
        success = self.controller.start_bot_for_pair(self.current_pair_id)
        if success:
            self.load_pairs()
        else:
            QMessageBox.critical(self, "Ошибка", "Не удалось запустить бота")

    def stop_pair(self):
        if not self.current_pair_id:
            QMessageBox.warning(self, "Ошибка", "Выберите пару")
            return
        self.controller.stop_bot_for_pair(self.current_pair_id)
        self.load_pairs()

    def update_pair_status(self, pair_id: str, status: str):
        """Обновляет статус пары в таблице"""
        self.load_pairs()


class PairConfigDialog(QDialog):
    def __init__(self, parent=None, config: PairConfig = None, exchange_default='bybit'):
        super().__init__(parent)
        self.config = config
        self.exchange_default = exchange_default
        self.init_ui()
        if config:
            self.load_config(config)

    def init_ui(self):
        self.setWindowTitle("Настройка пары")
        self.setModal(True)
        self.resize(400, 550)
        layout = QVBoxLayout()
        
        basic_group = QGroupBox("Основные")
        basic_layout = QFormLayout()
        self.symbol_edit = QLineEdit()
        self.symbol_edit.setPlaceholderText("Напр: BTCUSDT")
        basic_layout.addRow("Символ:", self.symbol_edit)
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("Напр: BTC/USDT")
        basic_layout.addRow("Имя:", self.name_edit)
        # Выбор биржи
        self.exchange_combo = QComboBox()
        self.exchange_combo.addItems(['bybit', 'mexc'])
        # устанавливаем значение по умолчанию
        self.exchange_combo.setCurrentText(self.exchange_default)
        basic_layout.addRow("Биржа:", self.exchange_combo)
        basic_group.setLayout(basic_layout)
        layout.addWidget(basic_group)
        
        # Остальные поля
        prec_group = QGroupBox("Точность")
        prec_layout = QFormLayout()
        self.price_prec = QSpinBox()
        self.price_prec.setRange(0, 10)
        self.price_prec.setValue(2)
        prec_layout.addRow("Цена (знаков):", self.price_prec)
        self.amount_prec = QSpinBox()
        self.amount_prec.setRange(0, 10)
        self.amount_prec.setValue(5)
        prec_layout.addRow("Объем (знаков):", self.amount_prec)
        prec_group.setLayout(prec_layout)
        layout.addWidget(prec_group)
        
        behav_group = QGroupBox("Поведение")
        behav_layout = QFormLayout()
        self.interval = QSpinBox()
        self.interval.setRange(1, 60)
        self.interval.setValue(5)
        self.interval.setSuffix(" сек")
        behav_layout.addRow("Интервал:", self.interval)
        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["sync", "strict"])
        behav_layout.addRow("Режим:", self.mode_combo)
        behav_group.setLayout(behav_layout)
        layout.addWidget(behav_group)
        
        risk_group = QGroupBox("Риски")
        risk_layout = QFormLayout()
        self.max_orders = QSpinBox()
        self.max_orders.setRange(1, 100)
        self.max_orders.setValue(30)
        risk_layout.addRow("Макс ордеров:", self.max_orders)
        self.max_balance = QDoubleSpinBox()
        self.max_balance.setRange(0, 100000)
        self.max_balance.setValue(1000)
        self.max_balance.setSuffix(" USDT")
        risk_layout.addRow("Макс баланс:", self.max_balance)
        risk_group.setLayout(risk_layout)
        layout.addWidget(risk_group)
        
        btn_layout = QHBoxLayout()
        self.btn_ok = QPushButton("OK")
        self.btn_ok.clicked.connect(self.accept)
        btn_layout.addWidget(self.btn_ok)
        self.btn_cancel = QPushButton("Отмена")
        self.btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_cancel)
        layout.addLayout(btn_layout)
        self.setLayout(layout)

    def load_config(self, config: PairConfig):
        self.symbol_edit.setText(config.symbol)
        self.name_edit.setText(config.display_name)
        self.exchange_combo.setCurrentText(config.exchange)
        self.price_prec.setValue(config.price_precision)
        self.amount_prec.setValue(config.amount_precision)
        self.interval.setValue(config.check_interval_sec)
        self.mode_combo.setCurrentText(config.mode)
        self.max_orders.setValue(config.max_open_orders)
        self.max_balance.setValue(config.max_buy_balance_usdt)

    def get_config(self) -> PairConfig:
        return PairConfig(
            symbol=self.symbol_edit.text().upper(),
            display_name=self.name_edit.text() or self.symbol_edit.text(),
            exchange=self.exchange_combo.currentText(),
            price_precision=self.price_prec.value(),
            amount_precision=self.amount_prec.value(),
            check_interval_sec=self.interval.value(),
            mode=self.mode_combo.currentText(),
            max_open_orders=self.max_orders.value(),
            max_buy_balance_usdt=self.max_balance.value()
        )