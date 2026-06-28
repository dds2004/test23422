# gui/views/backtest_view.py

import os
import pandas as pd
from datetime import datetime
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QGroupBox, QFormLayout, QLineEdit, QSpinBox,
    QDoubleSpinBox, QComboBox, QLabel, QTextEdit,
    QMessageBox, QProgressBar, QFileDialog, QTableWidget,
    QTableWidgetItem, QHeaderView
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal

from services.data_fetcher import DataFetcher
from services.backtester import Backtester
from services.pair_manager import PairManager
from utils.csv_parser import load_grid_levels

class BacktestWorker(QThread):
    """Поток для выполнения бэктеста"""
    progress = pyqtSignal(int)
    status = pyqtSignal(str)
    finished = pyqtSignal(dict)
    error = pyqtSignal(str)
    
    def __init__(self, levels, df, initial_balance, fee):
        super().__init__()
        self.levels = levels
        self.df = df
        self.initial_balance = initial_balance
        self.fee = fee
    
    def run(self):
        try:
            self.status.emit("🚀 Запуск бэктеста...")
            self.progress.emit(10)
            
            backtester = Backtester(self.initial_balance)
            stats = backtester.run_backtest(
                self.levels,
                self.df,
                self.fee
            )
            
            self.progress.emit(100)
            self.status.emit("✅ Бэктест завершен!")
            
            # Добавляем статистику сделок
            stats['trades'] = backtester.trades
            
            self.finished.emit(stats)
            
        except Exception as e:
            self.error.emit(str(e))

class BacktestView(QWidget):
    """Виджет для бэктеста"""
    
    def __init__(self, pair_manager: PairManager):
        super().__init__()
        self.pair_manager = pair_manager
        self.data_fetcher = DataFetcher()
        self.current_stats = None
        self.current_df = None          # Добавлено
        self.current_levels = []        # Добавлено
        
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout()
        
        # Верхняя панель настроек
        settings_group = QGroupBox("Настройки бэктеста")
        settings_layout = QHBoxLayout()
        
        # Левая часть
        left_layout = QVBoxLayout()
        
        # Выбор пары
        pair_layout = QHBoxLayout()
        pair_layout.addWidget(QLabel("Пара:"))
        self.pair_combo = QComboBox()
        self.pair_combo.currentTextChanged.connect(self.on_pair_changed)
        pair_layout.addWidget(self.pair_combo)
        left_layout.addLayout(pair_layout)
        
        # Настройки данных
        data_layout = QHBoxLayout()
        data_layout.addWidget(QLabel("Период:"))
        self.period_combo = QComboBox()
        self.period_combo.addItems(["1mo", "3mo", "6mo", "1y"])
        self.period_combo.setCurrentText("3mo")
        data_layout.addWidget(self.period_combo)
        
        data_layout.addWidget(QLabel("Интервал:"))
        self.interval_combo = QComboBox()
        self.interval_combo.addItems(["1h", "4h", "1d"])
        self.interval_combo.setCurrentText("4h")
        data_layout.addWidget(self.interval_combo)
        
        left_layout.addLayout(data_layout)
        
        settings_layout.addLayout(left_layout)
        
        # Правая часть
        right_layout = QVBoxLayout()
        
        # Настройки бэктеста
        test_layout = QHBoxLayout()
        test_layout.addWidget(QLabel("Баланс (USDT):"))
        self.balance_spin = QDoubleSpinBox()
        self.balance_spin.setRange(10, 100000)
        self.balance_spin.setValue(1000)
        self.balance_spin.setSingleStep(100)
        test_layout.addWidget(self.balance_spin)
        
        test_layout.addWidget(QLabel("Комиссия (%):"))
        self.fee_spin = QDoubleSpinBox()
        self.fee_spin.setRange(0, 5)
        self.fee_spin.setValue(0.1)
        self.fee_spin.setSingleStep(0.05)
        test_layout.addWidget(self.fee_spin)
        
        right_layout.addLayout(test_layout)
        
        settings_layout.addLayout(right_layout)
        
        settings_group.setLayout(settings_layout)
        layout.addWidget(settings_group)
        
        # Кнопки
        btn_layout = QHBoxLayout()
        
        self.btn_load_data = QPushButton("📥 Загрузить данные")
        self.btn_load_data.clicked.connect(self.load_data)
        btn_layout.addWidget(self.btn_load_data)
        
        self.btn_load_csv = QPushButton("📂 Загрузить CSV")
        self.btn_load_csv.clicked.connect(self.load_csv)
        btn_layout.addWidget(self.btn_load_csv)
        
        self.btn_run = QPushButton("▶️ Запустить бэктест")
        self.btn_run.clicked.connect(self.run_backtest)
        self.btn_run.setStyleSheet("background-color: #2196F3; color: white; font-weight: bold;")
        btn_layout.addWidget(self.btn_run)
        
        self.btn_export = QPushButton("💾 Экспорт отчета")
        self.btn_export.clicked.connect(self.export_report)
        btn_layout.addWidget(self.btn_export)
        
        self.btn_refresh = QPushButton("🔄 Обновить пары")   # НОВАЯ КНОПКА
        self.btn_refresh.clicked.connect(self.load_pairs)
        btn_layout.addWidget(self.btn_refresh)

        self.btn_clear_cache = QPushButton("🗑️ Очистить кэш")
        self.btn_clear_cache.clicked.connect(self.clear_cache)
        btn_layout.addWidget(self.btn_clear_cache)
        
        btn_layout.addStretch()
        layout.addLayout(btn_layout)
        
        # Прогресс
        self.progress = QProgressBar()
        self.progress.setVisible(False)
        layout.addWidget(self.progress)
        
        # Информация о данных
        self.info_label = QLabel("📋 Данные не загружены")
        self.info_label.setStyleSheet("padding: 5px; background-color: #f0f0f0;")
        layout.addWidget(self.info_label)
        
        # Результаты
        result_group = QGroupBox("Результаты бэктеста")
        result_layout = QVBoxLayout()
        
        # Таблица результатов
        self.result_table = QTableWidget()
        self.result_table.setColumnCount(4)
        self.result_table.setHorizontalHeaderLabels([
            "Показатель", "Значение", "Показатель", "Значение"
        ])
        self.result_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        result_layout.addWidget(self.result_table)
        
        # Лог
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMaximumHeight(150)
        self.log_text.setStyleSheet("font-family: monospace; font-size: 10px;")
        result_layout.addWidget(self.log_text)
        
        result_group.setLayout(result_layout)
        layout.addWidget(result_group)
        
        self.setLayout(layout)
        
        # Загружаем список пар при старте
        self.load_pairs()
    
    # ========== НОВЫЙ МЕТОД ДЛЯ ОБНОВЛЕНИЯ ПРИ ПОКАЗЕ ВКЛАДКИ ==========
    def showEvent(self, event):
        """Вызывается, когда вкладка становится видимой"""
        super().showEvent(event)
        self.load_pairs()  # Обновляем список пар при переключении
    
    def load_pairs(self):
        """Загружает список пар для выбора"""
        pairs = self.pair_manager.get_all_pairs()
        self.pair_combo.clear()
        
        for pair in pairs:
            self.pair_combo.addItem(pair.display_name, pair.id)
        
        if pairs:
            self.pair_combo.setCurrentIndex(0)
            self.on_pair_changed()
            self.log_text.append(f"🔄 Загружено {len(pairs)} пар")
        else:
            self.log_text.append("⚠️ Нет добавленных пар. Перейдите на вкладку 'Пары' и добавьте.")
            self.info_label.setText("⚠️ Нет пар. Добавьте пару на вкладке 'Пары'.")
    
    def clear_cache(self):
        """Очищает кэш исторических данных"""
        cache_dir = "data/historical"
        deleted = 0
        if os.path.exists(cache_dir):
            for file in os.listdir(cache_dir):
                if file.endswith('.csv'):
                    file_path = os.path.join(cache_dir, file)
                    try:
                        os.remove(file_path)
                        deleted += 1
                    except Exception as e:
                        self.log_text.append(f"⚠️ Не удалось удалить {file}: {e}")
            if deleted > 0:
                QMessageBox.information(self, "Успех", f"Удалено {deleted} файлов кэша.")
                self.log_text.append(f"🗑️ Очищено {deleted} файлов кэша")
            else:
                QMessageBox.information(self, "Информация", "Кэш уже пуст.")
        else:
            QMessageBox.information(self, "Информация", "Папка кэша не найдена.")

    def on_pair_changed(self):
        """При смене пары обновляем информацию"""
        pair_id = self.pair_combo.currentData()
        if pair_id:
            pair = self.pair_manager.get_pair(pair_id)
            if pair:
                self.info_label.setText(f"📌 Выбрана пара: {pair.display_name} ({pair.symbol})")
                # Можно загрузить сохраненные уровни из БД
                levels = self.pair_manager.get_grid_levels(pair_id)
                if levels:
                    self.current_levels = levels
                    self.log_text.append(f"📊 Загружено {len(levels)} уровней из БД")
    
    def load_data(self):
        """Загружает исторические данные"""
        try:
            pair_id = self.pair_combo.currentData()
            if not pair_id:
                QMessageBox.warning(self, "Ошибка", "Выберите пару")
                return
            
            pair = self.pair_manager.get_pair(pair_id)
            if not pair:
                QMessageBox.warning(self, "Ошибка", "Пара не найдена")
                return
            
            period = self.period_combo.currentText()
            interval = self.interval_combo.currentText()
            
            self.log_text.append(f"📥 Загрузка данных для {pair.symbol}...")
            self.info_label.setText(f"⏳ Загрузка данных для {pair.symbol}...")
            
            # Загружаем данные
            df = self.data_fetcher.get_historical_data(
                pair.symbol,
                period=period,
                interval=interval
            )
            
            if df.empty:
                QMessageBox.warning(self, "Ошибка", "Не удалось загрузить данные")
                self.info_label.setText("❌ Данные не загружены")
                return
            
            self.current_df = df
            
            self.info_label.setText(
                f"✅ Загружено {len(df)} свечей | "
                f"Период: {df.index[0]} - {df.index[-1]} | "
                f"Цена: {df['Close'].min():.2f} - {df['Close'].max():.2f}"
            )
            
            self.log_text.append(f"✅ Загружено {len(df)} свечей")
            
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))
            self.log_text.append(f"❌ Ошибка: {str(e)}")
            self.info_label.setText("❌ Ошибка загрузки данных")
    
    def load_csv(self):
        """Загружает CSV с уровнями"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Выберите CSV файл с уровнями",
            "data/csv_plans",
            "CSV Files (*.csv)"
        )
        
        if not file_path:
            return
        
        try:
            self.current_levels = load_grid_levels(file_path)
            
            if not self.current_levels:
                QMessageBox.warning(self, "Ошибка", "CSV файл пуст или имеет неверный формат")
                return
            
            self.log_text.append(f"📂 Загружен CSV: {os.path.basename(file_path)}")
            self.log_text.append(f"📊 Уровней: {len(self.current_levels)}")
            
            # ===== ОБНОВЛЯЕМ info_label =====
            self.info_label.setText(
                f"✅ CSV загружен: {os.path.basename(file_path)} | "
                f"Уровней: {len(self.current_levels)}"
            )
            
            QMessageBox.information(
                self, 
                "Успех", 
                f"Загружено {len(self.current_levels)} уровней"
            )
            
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))
            self.log_text.append(f"❌ Ошибка загрузки CSV: {str(e)}")
    
    def run_backtest(self):
        """Запускает бэктест"""
        # Проверяем наличие данных
        if not hasattr(self, 'current_df') or self.current_df is None:
            QMessageBox.warning(self, "Ошибка", "Сначала загрузите исторические данные")
            return
        
        if not self.current_levels or len(self.current_levels) == 0:
            QMessageBox.warning(self, "Ошибка", "Сначала загрузите CSV с уровнями")
            return
        
        # Проверяем уровни
        if len(self.current_levels) < 2:
            QMessageBox.warning(self, "Ошибка", "Минимум 2 уровня для сетки")
            return
        
        # Получаем настройки
        initial_balance = self.balance_spin.value()
        fee = self.fee_spin.value() / 100  # Конвертируем в десятичную дробь
        
        # Показываем прогресс
        self.progress.setVisible(True)
        self.progress.setValue(0)
        self.btn_run.setEnabled(False)
        
        self.log_text.append("🚀 Запуск бэктеста...")
        self.log_text.append(f"💰 Баланс: {initial_balance} USDT")
        self.log_text.append(f"📊 Уровней: {len(self.current_levels)}")
        self.log_text.append("-" * 50)
        
        # Создаем и запускаем поток
        self.worker = BacktestWorker(
            self.current_levels,
            self.current_df,
            initial_balance,
            fee
        )
        
        self.worker.progress.connect(self.update_progress)
        self.worker.status.connect(self.update_status)
        self.worker.finished.connect(self.on_backtest_finished)
        self.worker.error.connect(self.on_backtest_error)
        
        self.worker.start()
    
    def update_progress(self, value):
        """Обновляет прогресс"""
        self.progress.setValue(value)
    
    def update_status(self, status):
        """Обновляет статус"""
        self.log_text.append(status)
    
    def on_backtest_finished(self, stats):
        """По окончании бэктеста"""
        self.progress.setVisible(False)
        self.btn_run.setEnabled(True)
        self.current_stats = stats
        
        # Отображаем результаты
        self.display_results(stats)
        
        # Показываем сделки
        self.display_trades(stats.get('trades', []))
        
        self.log_text.append("-" * 50)
        self.log_text.append(f"✅ Бэктест завершен!")
        self.log_text.append(f"💰 Итоговый баланс: {stats['final_balance']:.2f} USDT")
        self.log_text.append(f"📈 Прибыль: {stats['total_pnl']:.2f} USDT ({stats['total_pnl_percent']:.2f}%)")
    
    def on_backtest_error(self, error):
        """При ошибке в бэктесте"""
        self.progress.setVisible(False)
        self.btn_run.setEnabled(True)
        QMessageBox.critical(self, "Ошибка", error)
        self.log_text.append(f"❌ Ошибка: {error}")
    
    def display_results(self, stats: dict):
        """Отображает результаты в таблице"""
        self.result_table.setRowCount(4)
        
        # Первая колонка
        data = [
            ("Начальный баланс", f"{stats.get('initial_balance', 1000):.2f} USDT"),
            ("Конечный баланс", f"{stats['final_balance']:.2f} USDT"),
            ("Прибыль/Убыток", f"{stats['total_pnl']:.2f} USDT"),
            ("Доходность", f"{stats['total_pnl_percent']:.2f}%")
        ]
        
        # Вторая колонка
        data2 = [
            ("Всего сделок", str(stats['total_trades'])),
            ("Успешных", f"{stats['win_trades']} ({stats['win_rate']*100:.1f}%)"),
            ("Убыточных", str(stats['loss_trades'])),
            ("Max/Min баланс", f"{stats['max_balance']:.2f} / {stats['min_balance']:.2f}")
        ]
        
        for i, (label, value) in enumerate(data):
            self.result_table.setItem(i, 0, QTableWidgetItem(label))
            self.result_table.setItem(i, 1, QTableWidgetItem(value))
            
            if i < len(data2):
                self.result_table.setItem(i, 2, QTableWidgetItem(data2[i][0]))
                self.result_table.setItem(i, 3, QTableWidgetItem(data2[i][1]))
    
    def display_trades(self, trades):
        """Отображает сделки"""
        if not trades:
            return
        
        self.log_text.append("\n📊 Сделки:")
        for i, trade in enumerate(trades[-10:], 1):  # Последние 10 сделок
            if trade['type'] in ['BUY', 'SELL']:
                self.log_text.append(
                    f"  {i}. {trade['type']}: {trade['amount_coins']:.4f} @ {trade['price']:.6f} "
                    f"(баланс: {trade['balance']:.2f})"
                )
        
        if len(trades) > 10:
            self.log_text.append(f"  ... и еще {len(trades) - 10} сделок")
    
    def export_report(self):
        """Экспорт отчета в файл"""
        if not self.current_stats:
            QMessageBox.warning(self, "Ошибка", "Сначала запустите бэктест")
            return
        
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Сохранить отчет",
            f"backtest_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
            "Text Files (*.txt)"
        )
        
        if not file_path:
            return
        
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write("=== ОТЧЕТ БЭКТЕСТА GRID СТРАТЕГИИ ===\n\n")
                f.write(f"Дата: {datetime.now()}\n")
                f.write(f"Пара: {self.pair_combo.currentText()}\n")
                f.write(f"Период: {self.period_combo.currentText()}\n")
                f.write(f"Интервал: {self.interval_combo.currentText()}\n\n")
                
                f.write("--- РЕЗУЛЬТАТЫ ---\n")
                for key, value in self.current_stats.items():
                    if key not in ['trades']:
                        f.write(f"{key}: {value}\n")
                
                f.write("\n--- СДЕЛКИ ---\n")
                for trade in self.current_stats.get('trades', []):
                    if trade['type'] in ['BUY', 'SELL']:
                        f.write(
                            f"{trade['timestamp']} | {trade['type']} | "
                            f"{trade['amount_coins']:.4f} @ {trade['price']:.6f} | "
                            f"баланс: {trade['balance']:.2f}\n"
                        )
            
            QMessageBox.information(self, "Успех", f"Отчет сохранен в:\n{file_path}")
            
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))