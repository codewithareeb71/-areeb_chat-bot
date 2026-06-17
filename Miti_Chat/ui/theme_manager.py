from PyQt6.QtGui import QPalette, QColor
from PyQt6.QtCore import QObject, pyqtSignal
from typing import Dict


class ThemeManager(QObject):
    theme_changed = pyqtSignal()
    _instance = None

    @classmethod
    def get_instance(cls, parent=None):
        if cls._instance is None:
            cls._instance = cls(parent)
        return cls._instance

    def __init__(self, parent=None):
        if ThemeManager._instance is not None:
            return
        super().__init__(parent)
        ThemeManager._instance = self
        self._current_theme = "dark"

    @property
    def current_theme(self) -> str:
        return self._current_theme

    def set_theme(self, theme: str):
        if theme == self._current_theme:
            return
        self._current_theme = theme
        self.theme_changed.emit()

    def toggle(self):
        self.set_theme("light" if self._current_theme == "dark" else "dark")

    def get_palette(self) -> QPalette:
        if self._current_theme == "light":
            return self._light_palette()
        return self._dark_palette()

    @staticmethod
    def _dark_palette() -> QPalette:
        p = QPalette()
        p.setColor(QPalette.ColorRole.Window, QColor("#212121"))
        p.setColor(QPalette.ColorRole.WindowText, QColor("#ececec"))
        p.setColor(QPalette.ColorRole.Base, QColor("#2f2f2f"))
        p.setColor(QPalette.ColorRole.AlternateBase, QColor("#3a3a3a"))
        p.setColor(QPalette.ColorRole.ToolTipBase, QColor("#2f2f2f"))
        p.setColor(QPalette.ColorRole.ToolTipText, QColor("#ececec"))
        p.setColor(QPalette.ColorRole.Text, QColor("#ececec"))
        p.setColor(QPalette.ColorRole.Button, QColor("#2f2f2f"))
        p.setColor(QPalette.ColorRole.ButtonText, QColor("#ececec"))
        p.setColor(QPalette.ColorRole.BrightText, QColor("#ef4444"))
        p.setColor(QPalette.ColorRole.Highlight, QColor("#10a37f"))
        p.setColor(QPalette.ColorRole.HighlightedText, QColor("#ffffff"))
        p.setColor(QPalette.ColorRole.PlaceholderText, QColor("#8e8e8e"))
        return p

    @staticmethod
    def _light_palette() -> QPalette:
        p = QPalette()
        p.setColor(QPalette.ColorRole.Window, QColor("#ffffff"))
        p.setColor(QPalette.ColorRole.WindowText, QColor("#2d2d2d"))
        p.setColor(QPalette.ColorRole.Base, QColor("#ffffff"))
        p.setColor(QPalette.ColorRole.AlternateBase, QColor("#f5f5f5"))
        p.setColor(QPalette.ColorRole.ToolTipBase, QColor("#ffffff"))
        p.setColor(QPalette.ColorRole.ToolTipText, QColor("#2d2d2d"))
        p.setColor(QPalette.ColorRole.Text, QColor("#2d2d2d"))
        p.setColor(QPalette.ColorRole.Button, QColor("#e5e5e5"))
        p.setColor(QPalette.ColorRole.ButtonText, QColor("#2d2d2d"))
        p.setColor(QPalette.ColorRole.BrightText, QColor("#dc2626"))
        p.setColor(QPalette.ColorRole.Highlight, QColor("#10a37f"))
        p.setColor(QPalette.ColorRole.HighlightedText, QColor("#ffffff"))
        p.setColor(QPalette.ColorRole.PlaceholderText, QColor("#9ca0b0"))
        return p

    def get_colors(self) -> Dict[str, str]:
        if self._current_theme == "light":
            return {
                "bg_primary": "#ffffff",
                "bg_secondary": "#f5f5f5",
                "bg_tertiary": "#ebebeb",
                "bg_surface": "#ffffff",
                "sidebar_bg": "#f0f0f0",
                "sidebar_hover": "#e5e5e5",
                "sidebar_active": "#d9d9d9",
                "input_bg": "#ffffff",
                "code_bg": "#f0f0f0",
                "hover": "#e5e5e5",
                "border": "#e0e0e0",
                "border_light": "#f0f0f0",
                "text_primary": "#1a1a1a",
                "text_secondary": "#6b6b6b",
                "text_muted": "#9ca0b0",
                "accent": "#10a37f",
                "accent_hover": "#0e8a6b",
                "accent_light": "#d9f0e8",
                "error": "#dc2626",
                "error_light": "#fce8e8",
                "warning": "#f59e0b",
                "warning_light": "#fef3c7",
                "success": "#059669",
                "success_light": "#d1fae5",
                "info": "#0284c7",
                "info_light": "#e0f2fe",
                "user_bubble": "#10a37f",
                "user_text": "#ffffff",
                "ai_bubble": "#f5f5f5",
                "ai_text": "#1a1a1a",
                "scrollbar_bg": "transparent",
                "scrollbar_handle": "#d0d0d0",
                "scrollbar_hover": "#b0b0b0",
                "shadow": "rgba(0,0,0,0.08)",
                "overlay": "rgba(0,0,0,0.3)",
                "button_secondary_bg": "#f0f0f0",
                "button_secondary_text": "#1a1a1a",
                "welcome_prompt_bg": "#f5f5f5",
                "chat_list_item_hover": "#e8e8e8",
            }
        return {
            "bg_primary": "#212121",
            "bg_secondary": "#1a1a1a",
            "bg_tertiary": "#2f2f2f",
            "bg_surface": "#2f2f2f",
            "sidebar_bg": "#171717",
            "sidebar_hover": "#2a2a2a",
            "sidebar_active": "#333333",
            "input_bg": "#2f2f2f",
            "code_bg": "#1a1a1a",
            "hover": "#333333",
            "border": "#424242",
            "border_light": "#333333",
            "text_primary": "#ececec",
            "text_secondary": "#b4b4b4",
            "text_muted": "#8e8e8e",
            "accent": "#10a37f",
            "accent_hover": "#0e8a6b",
            "accent_light": "#1a3a32",
            "error": "#ef4444",
            "error_light": "#3a1a1a",
            "warning": "#f59e0b",
            "warning_light": "#3a2e0a",
            "success": "#10b981",
            "success_light": "#0a2e1a",
            "info": "#38bdf8",
            "info_light": "#0a2e3a",
            "user_bubble": "#10a37f",
            "user_text": "#ffffff",
            "ai_bubble": "#2f2f2f",
            "ai_text": "#ececec",
            "scrollbar_bg": "transparent",
            "scrollbar_handle": "#555555",
            "scrollbar_hover": "#777777",
            "shadow": "rgba(0,0,0,0.25)",
            "overlay": "rgba(0,0,0,0.5)",
            "button_secondary_bg": "#333333",
            "button_secondary_text": "#ececec",
            "welcome_prompt_bg": "#2a2a2a",
            "chat_list_item_hover": "#2a2a2a",
        }

    def get_stylesheet(self) -> str:
        c = self.get_colors()
        return f"""
            QMainWindow, QDialog, QWidget {{
                background-color: {c['bg_primary']};
                color: {c['text_primary']};
                font-family: 'Segoe UI', -apple-system, sans-serif;
            }}
            QScrollArea {{
                background: transparent;
                border: none;
            }}
            QScrollBar:vertical {{
                background: {c['scrollbar_bg']};
                width: 6px;
                margin: 0;
            }}
            QScrollBar::handle:vertical {{
                background: {c['scrollbar_handle']};
                border-radius: 3px;
                min-height: 30px;
            }}
            QScrollBar::handle:vertical:hover {{
                background: {c['scrollbar_hover']};
            }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
                height: 0;
            }}
            QScrollBar:horizontal {{
                background: {c['scrollbar_bg']};
                height: 6px;
            }}
            QScrollBar::handle:horizontal {{
                background: {c['scrollbar_handle']};
                border-radius: 3px;
                min-width: 30px;
            }}
            QScrollBar::handle:horizontal:hover {{
                background: {c['scrollbar_hover']};
            }}
            QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
                width: 0;
            }}
            QTextEdit, QPlainTextEdit, QLineEdit {{
                background-color: {c['input_bg']};
                color: {c['text_primary']};
                border: 1.5px solid {c['border']};
                border-radius: 10px;
                padding: 10px 16px;
                font-size: 14px;
                selection-background-color: {c['accent']};
                selection-color: #ffffff;
            }}
            QTextEdit:focus, QPlainTextEdit:focus, QLineEdit:focus {{
                border: 1.5px solid {c['accent']};
            }}
            QTextEdit:hover, QPlainTextEdit:hover, QLineEdit:hover {{
                border: 1.5px solid {c['accent']};
            }}
            QPushButton {{
                background-color: {c['accent']};
                color: #ffffff;
                border: none;
                border-radius: 10px;
                padding: 10px 22px;
                font-size: 14px;
                font-weight: 600;
                min-height: 18px;
            }}
            QPushButton:hover {{
                background-color: {c['accent_hover']};
            }}
            QPushButton:pressed {{
                background-color: {c['accent']};
            }}
            QPushButton:disabled {{
                background-color: {c['bg_surface']};
                color: {c['text_muted']};
            }}
            QLabel {{
                color: {c['text_primary']};
                background: transparent;
            }}
            QComboBox {{
                background-color: {c['input_bg']};
                color: {c['text_primary']};
                border: 1px solid {c['border']};
                border-radius: 8px;
                padding: 6px 12px;
                font-size: 13px;
                min-height: 20px;
            }}
            QComboBox::drop-down {{
                border: none;
                width: 24px;
            }}
            QComboBox:hover {{
                border: 1px solid {c['accent']};
            }}
            QComboBox QAbstractItemView {{
                background-color: {c['bg_secondary']};
                color: {c['text_primary']};
                border: 1px solid {c['border']};
                border-radius: 8px;
                selection-background-color: {c['accent_light']};
                padding: 4px;
                outline: none;
            }}
            QListWidget {{
                background: transparent;
                border: none;
                outline: none;
                padding: 4px 0;
            }}
            QListWidget::item {{
                padding: 0;
                border-radius: 8px;
                margin: 1px 0;
            }}
            QListWidget::item:hover {{
                background: {c['sidebar_hover']};
            }}
            QListWidget::item:selected {{
                background: {c['sidebar_active']};
            }}
            QMenu {{
                background-color: {c['bg_surface']};
                border: 1px solid {c['border']};
                border-radius: 12px;
                padding: 6px;
            }}
            QMenu::item {{
                padding: 8px 28px 8px 14px;
                border-radius: 6px;
                font-size: 13px;
            }}
            QMenu::item:selected {{
                background-color: {c['accent_light']};
            }}
            QMenu::separator {{
                height: 1px;
                background: {c['border']};
                margin: 4px 12px;
            }}
            QToolTip {{
                background-color: {c['bg_surface']};
                color: {c['text_primary']};
                border: 1px solid {c['border']};
                border-radius: 6px;
                padding: 6px 10px;
                font-size: 12px;
            }}
            QCheckBox {{
                spacing: 8px;
                font-size: 13px;
            }}
            QCheckBox::indicator {{
                width: 18px;
                height: 18px;
                border-radius: 4px;
                border: 2px solid {c['text_muted']};
            }}
            QCheckBox::indicator:checked {{
                background-color: {c['accent']};
                border-color: {c['accent']};
            }}
            QCheckBox::indicator:hover {{
                border-color: {c['accent']};
            }}
            QSplitter::handle {{
                background-color: {c['border']};
                width: 1px;
            }}
            QProgressBar {{
                background-color: {c['bg_tertiary']};
                border-radius: 4px;
                height: 6px;
                text-align: center;
                border: none;
            }}
            QProgressBar::chunk {{
                background-color: {c['accent']};
                border-radius: 4px;
            }}
            QTabWidget::pane {{
                background: {c['bg_primary']};
                border: none;
                border-top: 1px solid {c['border']};
            }}
            QTabBar::tab {{
                background: transparent;
                color: {c['text_secondary']};
                padding: 10px 22px;
                font-size: 13px;
                font-weight: 500;
                border-bottom: 2px solid transparent;
                min-height: 20px;
            }}
            QTabBar::tab:hover {{
                color: {c['text_primary']};
            }}
            QTabBar::tab:selected {{
                color: {c['accent']};
                border-bottom: 2px solid {c['accent']};
            }}
            QSpinBox {{
                background-color: {c['input_bg']};
                color: {c['text_primary']};
                border: 1px solid {c['border']};
                border-radius: 8px;
                padding: 6px 12px;
                font-size: 13px;
                min-height: 20px;
            }}
            QSpinBox:focus {{
                border: 1px solid {c['accent']};
            }}
            QMessageBox {{
                background-color: {c['bg_primary']};
            }}
            QMessageBox QLabel {{
                color: {c['text_primary']};
                font-size: 13px;
            }}
            QMessageBox QPushButton {{
                min-width: 80px;
            }}
        """
