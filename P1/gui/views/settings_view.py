# gui/views/settings_view.py

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, QFormLayout,
    QLabel, QLineEdit, QComboBox, QCheckBox, QPushButton,
    QSpinBox, QDoubleSpinBox, QMessageBox, QFileDialog
)
from PyQt6.QtCore import pyqtSignal
from gui.controllers import BotController

class SettingsView(QWidget):
    theme_changed = pyqtSignal(str)
    
    def __init__(self, controller: BotController):
        super().__init__()
        self.controller = controller
        self.settings = controller.settings
        self.cred_manager = controller.cred_manager
        self.init_ui()
        self.load_settings()

    def init_ui(self):
        layout = QVBoxLayout()
        
        # === Биржи и API-ключи ===
        cred_group = QGroupBox("API-ключи")
        cred_layout = QVBoxLayout()
        
        self.key_inputs = {}
        for ex in ['bybit', 'mexc']:
            ex_group = QGroupBox(ex.upper())
            ex_layout = QFormLayout()
            
            api_key_edit = QLineEdit()
            api_key_edit.setPlaceholderText(f"API Key для {ex}")
            api_key_edit.setEchoMode(QLineEdit.EchoMode.Password)
            ex_layout.addRow("API Key:", api_key_edit)
            
            api_secret_edit = QLineEdit()
            api_secret_edit.setPlaceholderText(f"API Secret для {ex}")
            api_secret_edit.setEchoMode(QLineEdit.EchoMode.Password)
            ex_layout.addRow("API Secret:", api_secret_edit)
            
            self.key_inputs[ex] = (api_key_edit, api_secret_edit)
            ex_group.setLayout(ex_layout)
            cred_layout.addWidget(ex_group)
        
        btn_save_keys = QPushButton("💾 Сохранить ключи")
        btn_save_keys.clicked.connect(self.save_keys)
        cred_layout.addWidget(btn_save_keys)
        
        cred_group.setLayout(cred_layout)
        layout.addWidget(cred_group)
        
        # === Общие настройки ===
        general_group = QGroupBox("Общие настройки")
        general_layout = QFormLayout()
        
        # Биржа по умолчанию
        self.default_exchange_combo = QComboBox()
        self.default_exchange_combo.addItems(['bybit', 'mexc'])
        general_layout.addRow("Биржа по умолчанию:", self.default_exchange_combo)
        
        # Тема
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(['dark', 'light'])
        self.theme_combo.currentTextChanged.connect(self.on_theme_change)
        general_layout.addRow("Тема:", self.theme_combo)
        
        # Интервал обновления цен (кэш)
        self.cache_interval = QSpinBox()
        self.cache_interval.setRange(1, 60)
        self.cache_interval.setSuffix(" сек")
        general_layout.addRow("Интервал обновления цен:", self.cache_interval)
        
        general_group.setLayout(general_layout)
        layout.addWidget(general_group)
        
        # === Логирование ===
        log_group = QGroupBox("Логирование")
        log_layout = QFormLayout()
        
        self.log_level = QComboBox()
        self.log_level.addItems(['DEBUG', 'INFO', 'WARNING', 'ERROR'])
        log_layout.addRow("Уровень логирования:", self.log_level)
        
        self.log_max_size = QSpinBox()
        self.log_max_size.setRange(1, 100)
        self.log_max_size.setSuffix(" МБ")
        log_layout.addRow("Макс. размер файла:", self.log_max_size)
        
        self.log_backup = QSpinBox()
        self.log_backup.setRange(1, 20)
        log_layout.addRow("Количество файлов:", self.log_backup)
        
        log_group.setLayout(log_layout)
        layout.addWidget(log_group)
        
        # === Telegram ===
        tg_group = QGroupBox("Telegram уведомления")
        tg_layout = QFormLayout()
        
        self.tg_token = QLineEdit()
        self.tg_token.setPlaceholderText("Bot Token")
        tg_layout.addRow("Токен бота:", self.tg_token)
        
        self.tg_chat = QLineEdit()
        self.tg_chat.setPlaceholderText("Chat ID")
        tg_layout.addRow("Chat ID:", self.tg_chat)
        
        btn_test_tg = QPushButton("📨 Отправить тестовое сообщение")
        btn_test_tg.clicked.connect(self.test_telegram)   # ← метод существует
        tg_layout.addRow(btn_test_tg)
        
        tg_group.setLayout(tg_layout)
        layout.addWidget(tg_group)
        
        # === Кнопки сохранения и экспорта ===
        btn_layout = QHBoxLayout()
        
        btn_save = QPushButton("💾 Сохранить все настройки")
        btn_save.clicked.connect(self.save_all_settings)
        btn_layout.addWidget(btn_save)
        
        btn_export = QPushButton("📤 Экспорт конфигурации")
        btn_export.clicked.connect(self.export_config)
        btn_layout.addWidget(btn_export)
        
        btn_import = QPushButton("📥 Импорт конфигурации")
        btn_import.clicked.connect(self.import_config)
        btn_layout.addWidget(btn_import)
        
        btn_layout.addStretch()
        layout.addLayout(btn_layout)
        
        self.setLayout(layout)

    def load_settings(self):
        """Загружает настройки из файлов"""
        # Загружаем ключи
        for ex in ['bybit', 'mexc']:
            creds = self.cred_manager.get_api_keys(ex)
            if creds:
                key_edit, secret_edit = self.key_inputs[ex]
                key_edit.setText(creds.get('api_key', ''))
                secret_edit.setText(creds.get('api_secret', ''))
        
        # Загружаем общие настройки
        default_ex = self.settings.get('exchange.default', 'bybit')
        self.default_exchange_combo.setCurrentText(default_ex)
        
        theme = self.settings.get('gui.theme', 'dark')
        self.theme_combo.setCurrentText(theme)
        
        cache_int = self.settings.get('cache.price_update_interval_sec', 5)
        self.cache_interval.setValue(cache_int)
        
        log_level = self.settings.get('logging.level', 'INFO')
        self.log_level.setCurrentText(log_level)
        
        log_size = self.settings.get('logging.max_file_size_mb', 10)
        self.log_max_size.setValue(log_size)
        
        log_backup = self.settings.get('logging.backup_count', 5)
        self.log_backup.setValue(log_backup)
        
        tg_token = self.settings.get('telegram.bot_token', '')
        self.tg_token.setText(tg_token)
        
        tg_chat = self.settings.get('telegram.chat_id', '')
        self.tg_chat.setText(tg_chat)

    def save_keys(self):
        """Сохраняет API-ключи"""
        for ex, (key_edit, secret_edit) in self.key_inputs.items():
            api_key = key_edit.text().strip()
            api_secret = secret_edit.text().strip()
            if api_key and api_secret:
                self.cred_manager.set_api_keys(ex, api_key, api_secret)
        QMessageBox.information(self, "Успех", "API-ключи сохранены")
        # Перезагружаем клиенты
        self.controller.reload_clients()

    def on_theme_change(self, theme: str):
        """При изменении темы отправляем сигнал"""
        self.theme_changed.emit(theme)

    def save_all_settings(self):
        """Сохраняет все настройки (кроме ключей)"""
        self.settings.set('exchange.default', self.default_exchange_combo.currentText())
        self.settings.set('gui.theme', self.theme_combo.currentText())
        self.settings.set('cache.price_update_interval_sec', self.cache_interval.value())
        self.settings.set('logging.level', self.log_level.currentText())
        self.settings.set('logging.max_file_size_mb', self.log_max_size.value())
        self.settings.set('logging.backup_count', self.log_backup.value())
        self.settings.set('telegram.bot_token', self.tg_token.text().strip())
        self.settings.set('telegram.chat_id', self.tg_chat.text().strip())
        self.settings.save()
        QMessageBox.information(self, "Успех", "Настройки сохранены")
        # Перезагружаем уведомления
        self.controller.notification.bot_token = self.tg_token.text().strip()
        self.controller.notification.chat_id = self.tg_chat.text().strip()
        self.controller.notification.enabled = bool(self.tg_token.text().strip() and self.tg_chat.text().strip())

    def test_telegram(self):
        """Отправляет тестовое уведомление в Telegram"""
        token = self.tg_token.text().strip()
        chat = self.tg_chat.text().strip()
        if not token or not chat:
            QMessageBox.warning(self, "Ошибка", "Заполните токен и Chat ID")
            return
        
        from services.notification_service import NotificationService
        ns = NotificationService(token, chat)
        success = ns.send_message("🔔 Тестовое уведомление из Crypto Grid Bot")
        
        if success:
            QMessageBox.information(self, "Успех", "Тестовое сообщение отправлено!")
        else:
            QMessageBox.critical(self, "Ошибка", 
                "Не удалось отправить сообщение. Проверьте:\n"
                "- Токен и Chat ID\n"
                "- Интернет-соединение\n"
                "- Не заблокирован ли API Telegram\n"
                "Подробности в логах (data/logs/bot.log).")

    def export_config(self):
        """Экспорт конфигурации (без ключей)"""
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Сохранить конфигурацию", "config_backup.json", "JSON (*.json)"
        )
        if not file_path:
            return
        try:
            import json
            data = {
                'pairs': self.controller.pair_manager.get_all_pairs(),
                'settings': self.settings.settings
            }
            # Преобразуем объекты в словари
            from models.pair import PairConfig
            def serialize_pair(p):
                return {k: v for k, v in p.__dict__.items() if not k.startswith('_')}
            data['pairs'] = [serialize_pair(p) for p in data['pairs']]
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, default=str)
            QMessageBox.information(self, "Успех", f"Конфигурация экспортирована в {file_path}")
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))

    def import_config(self):
        """Импорт конфигурации"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Загрузить конфигурацию", "", "JSON (*.json)"
        )
        if not file_path:
            return
        try:
            import json
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            # Восстановление пар (упрощённо)
            if 'pairs' in data:
                from models.pair import PairConfig
                for p_data in data['pairs']:
                    # Проверяем, есть ли уже такая пара
                    existing = self.controller.pair_manager.get_all_pairs()
                    exists = any(p.symbol == p_data['symbol'] for p in existing)
                    if not exists:
                        config = PairConfig(**p_data)
                        self.controller.pair_manager.add_pair(config)
            if 'settings' in data:
                self.settings.save(data['settings'])
                self.load_settings()
            QMessageBox.information(self, "Успех", "Конфигурация импортирована")
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))