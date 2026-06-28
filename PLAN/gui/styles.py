# gui/styles.py

DARK_THEME = """
QMainWindow {
    background-color: #1e1e1e;
}
QTabWidget::pane {
    border: 1px solid #333333;
    background-color: #252525;
}
QTabBar::tab {
    background-color: #333333;
    color: #ffffff;
    padding: 8px 16px;
    margin-right: 2px;
}
QTabBar::tab:selected {
    background-color: #4CAF50;
    color: white;
}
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
    padding: 0 5px 0 5px;
}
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
QTableWidget {
    background-color: #252525;
    color: #ffffff;
    gridline-color: #333333;
    selection-background-color: #4CAF50;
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
QLabel {
    color: #ffffff;
}
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox {
    background-color: #333333;
    color: #ffffff;
    border: 1px solid #555555;
    padding: 5px;
    border-radius: 4px;
}
QTextEdit {
    background-color: #1a1a1a;
    color: #00ff00;
    border: 1px solid #333333;
    font-family: monospace;
}
QProgressBar {
    border: 1px solid #555555;
    border-radius: 5px;
    text-align: center;
    color: #ffffff;
}
QProgressBar::chunk {
    background-color: #4CAF50;
    border-radius: 5px;
}
QStatusBar {
    background-color: #1a1a1a;
    color: #ffffff;
}
"""

LIGHT_THEME = """
QMainWindow {
    background-color: #f0f0f0;
}
QTabWidget::pane {
    border: 1px solid #cccccc;
    background-color: #ffffff;
}
QTabBar::tab {
    background-color: #e0e0e0;
    color: #333333;
    padding: 8px 16px;
    margin-right: 2px;
}
QTabBar::tab:selected {
    background-color: #4CAF50;
    color: white;
}
QGroupBox {
    border: 1px solid #cccccc;
    border-radius: 5px;
    margin-top: 10px;
    color: #333333;
    font-weight: bold;
}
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
QTableWidget {
    background-color: #ffffff;
    color: #333333;
    gridline-color: #e0e0e0;
}
QHeaderView::section {
    background-color: #e0e0e0;
    color: #333333;
    padding: 5px;
}
QLabel {
    color: #333333;
}
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox {
    background-color: #ffffff;
    color: #333333;
    border: 1px solid #cccccc;
    padding: 5px;
}
QTextEdit {
    background-color: #ffffff;
    color: #333333;
    border: 1px solid #cccccc;
}
"""

def get_theme(theme_name="dark"):
    """Возвращает тему по имени"""
    if theme_name.lower() == "light":
        return LIGHT_THEME
    return DARK_THEME