# app.py
import sys
from PyQt6.QtWidgets import QApplication
from gui.main_window import MainWindow
from services.settings_manager import SettingsManager
from loguru import logger
import os

def setup_logging():
    settings = SettingsManager()
    log_level = settings.get('logging.level', 'INFO')
    log_to_file = settings.get('logging.log_to_file', True)
    log_path = settings.get('logging.log_path', 'data/logs/bot.log')
    max_size = settings.get('logging.max_file_size_mb', 10) * 1024 * 1024
    backup_count = settings.get('logging.backup_count', 5)
    
    logger.remove()  # убрать стандартный
    logger.add(sys.stdout, level=log_level, colorize=True)
    if log_to_file:
        os.makedirs(os.path.dirname(log_path), exist_ok=True)
        logger.add(
            log_path,
            rotation=max_size,
            retention=backup_count,
            level=log_level,
            format="{time:YYYY-MM-DD HH:mm:ss} - {name} - {level} - {message}"
        )

def main():
    setup_logging()
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()