# gui/styles.py

DARK_THEME = """
/* Главное окно */
QMainWindow, QDialog {
    background-color: #1e1e1e;
    color: #ffffff;
}

/* Вкладки */
QTabWidget::pane {
    border: 1px solid #333333;
    background-color: #252525;
}
QTabBar::tab {
    background: #333333;
    color: #ffffff;
    padding: 8px 16px;
    margin-right: 2px;
    border-top-left-radius: 4px;
    border-top-right-radius: 4px;
}
QTabBar::tab:selected {
    background: #4CAF50;
    color: white;
}
QTabBar::tab:hover:!selected {
    background: #3a3a3a;
}

/* Группы */
QGroupBox {
    border: 1px solid #333333;
    border-radius: 5px;
    margin-top: 10px;
    color: #ffffff;
    font-weight: bold;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 5px;
}

/* Кнопки */
QPushButton {
    background-color: #3a3a3a;
    color: #ffffff;
    border: 1px solid #555555;
    padding: 6px 12px;
    border-radius: 4px;
}
QPushButton:hover {
    background-color: #4a4a4a;
}
QPushButton:pressed {
    background-color: #2a2a2a;
}
QPushButton:disabled {
    background-color: #2a2a2a;
    color: #666666;
}

/* Таблицы */
QTableWidget {
    background-color: #252525;
    color: #ffffff;
    gridline-color: #333333;
    selection-background-color: #4CAF50;
    selection-color: white;
}
QTableWidget::item {
    padding: 5px;
}
QHeaderView::section {
    background-color: #333333;
    color: #ffffff;
    padding: 5px;
    border: 1px solid #444444;
}
QTableCornerButton::section {
    background-color: #333333;
}

/* Поля ввода */
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox, QTextEdit, QPlainTextEdit {
    background-color: #333333;
    color: #ffffff;
    border: 1px solid #555555;
    padding: 5px;
    border-radius: 4px;
}
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus, QTextEdit:focus {
    border: 1px solid #4CAF50;
}
QComboBox::drop-down {
    border: none;
}
QComboBox::down-arrow {
    image: none;
    border-left: 5px solid transparent;
    border-right: 5px solid transparent;
    border-top: 5px solid #aaaaaa;
    margin-right: 5px;
}
QComboBox QAbstractItemView {
    background-color: #333333;
    color: #ffffff;
    selection-background-color: #4CAF50;
}

/* Метки */
QLabel {
    color: #ffffff;
}

/* Прогресс-бар */
QProgressBar {
    border: 1px solid #555555;
    border-radius: 5px;
    text-align: center;
    color: #ffffff;
    background-color: #2a2a2a;
}
QProgressBar::chunk {
    background-color: #4CAF50;
    border-radius: 5px;
}

/* Статус-бар */
QStatusBar {
    background-color: #1a1a1a;
    color: #ffffff;
}

/* Скроллбары */
QScrollBar:vertical {
    background: #2a2a2a;
    width: 12px;
    border-radius: 6px;
}
QScrollBar::handle:vertical {
    background: #555555;
    border-radius: 6px;
    min-height: 20px;
}
QScrollBar::handle:vertical:hover {
    background: #777777;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}
QScrollBar:horizontal {
    background: #2a2a2a;
    height: 12px;
    border-radius: 6px;
}
QScrollBar::handle:horizontal {
    background: #555555;
    border-radius: 6px;
    min-width: 20px;
}
QScrollBar::handle:horizontal:hover {
    background: #777777;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0px;
}

/* Меню */
QMenuBar {
    background-color: #1e1e1e;
    color: #ffffff;
}
QMenuBar::item {
    background-color: transparent;
    padding: 5px 10px;
}
QMenuBar::item:selected {
    background-color: #4CAF50;
}
QMenu {
    background-color: #2a2a2a;
    color: #ffffff;
    border: 1px solid #444444;
}
QMenu::item {
    padding: 5px 20px;
}
QMenu::item:selected {
    background-color: #4CAF50;
}

/* Подсказки */
QToolTip {
    background-color: #333333;
    color: #ffffff;
    border: 1px solid #555555;
    padding: 5px;
    border-radius: 4px;
}

/* Списки и деревья */
QListWidget, QTreeWidget {
    background-color: #252525;
    color: #ffffff;
    border: 1px solid #555555;
    border-radius: 4px;
}
QListWidget::item:selected, QTreeWidget::item:selected {
    background-color: #4CAF50;
}

/* CheckBox, RadioButton */
QCheckBox, QRadioButton {
    color: #ffffff;
}
QCheckBox::indicator, QRadioButton::indicator {
    width: 16px;
    height: 16px;
}
QCheckBox::indicator:unchecked, QRadioButton::indicator:unchecked {
    background-color: #333333;
    border: 1px solid #555555;
    border-radius: 3px;
}
QCheckBox::indicator:checked, QRadioButton::indicator:checked {
    background-color: #4CAF50;
    border: 1px solid #4CAF50;
    border-radius: 3px;
}
"""

LIGHT_THEME = """
/* Главное окно */
QMainWindow, QDialog {
    background-color: #f0f0f0;
    color: #333333;
}

/* Вкладки */
QTabWidget::pane {
    border: 1px solid #cccccc;
    background-color: #ffffff;
}
QTabBar::tab {
    background: #e0e0e0;
    color: #333333;
    padding: 8px 16px;
    margin-right: 2px;
    border-top-left-radius: 4px;
    border-top-right-radius: 4px;
}
QTabBar::tab:selected {
    background: #4CAF50;
    color: white;
}
QTabBar::tab:hover:!selected {
    background: #d0d0d0;
}

/* Группы */
QGroupBox {
    border: 1px solid #cccccc;
    border-radius: 5px;
    margin-top: 10px;
    color: #333333;
    font-weight: bold;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 5px;
}

/* Кнопки */
QPushButton {
    background-color: #e0e0e0;
    color: #333333;
    border: 1px solid #cccccc;
    padding: 6px 12px;
    border-radius: 4px;
}
QPushButton:hover {
    background-color: #d0d0d0;
}
QPushButton:pressed {
    background-color: #c0c0c0;
}
QPushButton:disabled {
    background-color: #e8e8e8;
    color: #999999;
}

/* Таблицы */
QTableWidget {
    background-color: #ffffff;
    color: #333333;
    gridline-color: #e0e0e0;
    selection-background-color: #4CAF50;
    selection-color: white;
}
QTableWidget::item {
    padding: 5px;
}
QHeaderView::section {
    background-color: #e0e0e0;
    color: #333333;
    padding: 5px;
    border: 1px solid #cccccc;
}
QTableCornerButton::section {
    background-color: #e0e0e0;
}

/* Поля ввода */
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox, QTextEdit, QPlainTextEdit {
    background-color: #ffffff;
    color: #333333;
    border: 1px solid #cccccc;
    padding: 5px;
    border-radius: 4px;
}
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus, QTextEdit:focus {
    border: 1px solid #4CAF50;
}
QComboBox::drop-down {
    border: none;
}
QComboBox::down-arrow {
    image: none;
    border-left: 5px solid transparent;
    border-right: 5px solid transparent;
    border-top: 5px solid #666666;
    margin-right: 5px;
}
QComboBox QAbstractItemView {
    background-color: #ffffff;
    color: #333333;
    selection-background-color: #4CAF50;
    selection-color: white;
}

/* Метки */
QLabel {
    color: #333333;
}

/* Прогресс-бар */
QProgressBar {
    border: 1px solid #cccccc;
    border-radius: 5px;
    text-align: center;
    color: #333333;
    background-color: #f0f0f0;
}
QProgressBar::chunk {
    background-color: #4CAF50;
    border-radius: 5px;
}

/* Статус-бар */
QStatusBar {
    background-color: #f0f0f0;
    color: #333333;
}

/* Скроллбары */
QScrollBar:vertical {
    background: #f0f0f0;
    width: 12px;
    border-radius: 6px;
}
QScrollBar::handle:vertical {
    background: #cccccc;
    border-radius: 6px;
    min-height: 20px;
}
QScrollBar::handle:vertical:hover {
    background: #aaaaaa;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}
QScrollBar:horizontal {
    background: #f0f0f0;
    height: 12px;
    border-radius: 6px;
}
QScrollBar::handle:horizontal {
    background: #cccccc;
    border-radius: 6px;
    min-width: 20px;
}
QScrollBar::handle:horizontal:hover {
    background: #aaaaaa;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0px;
}

/* Меню */
QMenuBar {
    background-color: #f0f0f0;
    color: #333333;
}
QMenuBar::item {
    background-color: transparent;
    padding: 5px 10px;
}
QMenuBar::item:selected {
    background-color: #4CAF50;
    color: white;
}
QMenu {
    background-color: #ffffff;
    color: #333333;
    border: 1px solid #cccccc;
}
QMenu::item {
    padding: 5px 20px;
}
QMenu::item:selected {
    background-color: #4CAF50;
    color: white;
}

/* Подсказки */
QToolTip {
    background-color: #ffffff;
    color: #333333;
    border: 1px solid #cccccc;
    padding: 5px;
    border-radius: 4px;
}

/* Списки и деревья */
QListWidget, QTreeWidget {
    background-color: #ffffff;
    color: #333333;
    border: 1px solid #cccccc;
    border-radius: 4px;
}
QListWidget::item:selected, QTreeWidget::item:selected {
    background-color: #4CAF50;
    color: white;
}

/* CheckBox, RadioButton */
QCheckBox, QRadioButton {
    color: #333333;
}
QCheckBox::indicator, QRadioButton::indicator {
    width: 16px;
    height: 16px;
}
QCheckBox::indicator:unchecked, QRadioButton::indicator:unchecked {
    background-color: #ffffff;
    border: 1px solid #cccccc;
    border-radius: 3px;
}
QCheckBox::indicator:checked, QRadioButton::indicator:checked {
    background-color: #4CAF50;
    border: 1px solid #4CAF50;
    border-radius: 3px;
}
"""

def get_theme(theme_name="dark"):
    if theme_name.lower() == "light":
        return LIGHT_THEME
    return DARK_THEME