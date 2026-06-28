# app.py - ГЛАВНЫЙ ФАЙЛ ДЛЯ ЗАПУСКА

import sys
from PyQt6.QtWidgets import QApplication

from gui.main_window import MainWindow

def main():
    # Создаем приложение
    app = QApplication(sys.argv)
    
    # Создаем главное окно
    window = MainWindow()
    window.show()
    
    # Запускаем
    sys.exit(app.exec())

if __name__ == "__main__":
    main()