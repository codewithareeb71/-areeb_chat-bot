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
        p.setColor(QPalette.ColorRole.Window, QColor("#0D1117"))
        p.setColor(QPalette.ColorRole.WindowText, QColor("#F8FAFC"))
        p.setColor(QPalette.ColorRole.Base, QColor("#161B22"))
        p.setColor(QPalette.ColorRole.AlternateBase, QColor("#1F2937"))
        p.setColor(QPalette.ColorRole.ToolTipBase, QColor("#1F2937"))
        p.setColor(QPalette.ColorRole.ToolTipText, QColor("#F8FAFC"))
        p.setColor(QPalette.ColorRole.Text, QColor("#F8FAFC"))
        p.setColor(QPalette.ColorRole.Button, QColor("#1F2937"))
        p.setColor(QPalette.ColorRole.ButtonText, QColor("#F8FAFC"))
        p.setColor(QPalette.ColorRole.BrightText, QColor("#ef4444"))
        p.setColor(QPalette.ColorRole.Highlight, QColor("#2563EB"))
        p.setColor(QPalette.ColorRole.HighlightedText, QColor("#ffffff"))
        p.setColor(QPalette.ColorRole.PlaceholderText, QColor("#94A3B8"))
        return p

    @staticmethod
    def _light_palette() -> QPalette:
        p = QPalette()
        p.setColor(QPalette.ColorRole.Window, QColor("#FFFFFF"))
        p.setColor(QPalette.ColorRole.WindowText, QColor("#0F172A"))
        p.setColor(QPalette.ColorRole.Base, QColor("#F8FAFC"))
        p.setColor(QPalette.ColorRole.AlternateBase, QColor("#FFFFFF"))
        p.setColor(QPalette.ColorRole.ToolTipBase, QColor("#FFFFFF"))
        p.setColor(QPalette.ColorRole.ToolTipText, QColor("#0F172A"))
        p.setColor(QPalette.ColorRole.Text, QColor("#0F172A"))
        p.setColor(QPalette.ColorRole.Button, QColor("#F1F5F9"))
        p.setColor(QPalette.ColorRole.ButtonText, QColor("#0F172A"))
        p.setColor(QPalette.ColorRole.BrightText, QColor("#dc2626"))
        p.setColor(QPalette.ColorRole.Highlight, QColor("#2563EB"))
        p.setColor(QPalette.ColorRole.HighlightedText, QColor("#ffffff"))
        p.setColor(QPalette.ColorRole.PlaceholderText, QColor("#64748B"))
        return p

    def get_colors(self) -> Dict[str, str]:
        if self._current_theme == "light":
            return {
                "bg_primary": "#FFFFFF",
                "bg_secondary": "#F8FAFC",
                "bg_tertiary": "#F1F5F9",
                "bg_surface": "#FFFFFF",
                "sidebar_bg": "#F1F5F9",
                "sidebar_hover": "#E2E8F0",
                "sidebar_active": "#CBD5E1",
                "input_bg": "#FFFFFF",
                "code_bg": "#F1F5F9",
                "hover": "#E2E8F0",
                "border": "#E2E8F0",
                "border_light": "#F1F5F9",
                "text_primary": "#0F172A",
                "text_secondary": "#475569",
                "text_muted": "#64748B",
                "accent": "#2563EB",
                "accent_hover": "#1D4ED8",
                "accent_light": "#DBEAFE",
                "error": "#dc2626",
                "error_light": "#FEE2E2",
                "warning": "#f59e0b",
                "warning_light": "#FEF3C7",
                "success": "#059669",
                "success_light": "#D1FAE5",
                "info": "#0284c7",
                "info_light": "#E0F2FE",
                "user_bubble": "#2563EB",
                "user_text": "#FFFFFF",
                "ai_bubble": "#FFFFFF",
                "ai_text": "#0F172A",
                "scrollbar_bg": "transparent",
                "scrollbar_handle": "#CBD5E1",
                "scrollbar_hover": "#94A3B8",
                "shadow": "rgba(0,0,0,0.06)",
                "overlay": "rgba(0,0,0,0.3)",
                "button_secondary_bg": "#F1F5F9",
                "button_secondary_text": "#0F172A",
                "welcome_prompt_bg": "#F1F5F9",
                "chat_list_item_hover": "#E2E8F0",
            }
        return {
            "bg_primary": "#0D1117",
            "bg_secondary": "#161B22",
            "bg_tertiary": "#1F2937",
            "bg_surface": "#1F2937",
            "sidebar_bg": "#0D1117",
            "sidebar_hover": "#1F2937",
            "sidebar_active": "#21262D",
            "input_bg": "#1F2937",
            "code_bg": "#0D1117",
            "hover": "#21262D",
            "border": "#30363D",
            "border_light": "#1F2937",
            "text_primary": "#F8FAFC",
            "text_secondary": "#CBD5E1",
            "text_muted": "#94A3B8",
            "accent": "#2563EB",
            "accent_hover": "#1D4ED8",
            "accent_light": "#1E3A5F",
            "error": "#ef4444",
            "error_light": "#3A1A1A",
            "warning": "#f59e0b",
            "warning_light": "#3A2E0A",
            "success": "#10b981",
            "success_light": "#0A2E1A",
            "info": "#38bdf8",
            "info_light": "#0A2E3A",
            "user_bubble": "#2563EB",
            "user_text": "#FFFFFF",
            "ai_bubble": "#1F2937",
            "ai_text": "#F8FAFC",
            "scrollbar_bg": "transparent",
            "scrollbar_handle": "#30363D",
            "scrollbar_hover": "#94A3B8",
            "shadow": "rgba(0,0,0,0.3)",
            "overlay": "rgba(0,0,0,0.6)",
            "button_secondary_bg": "#21262D",
            "button_secondary_text": "#F8FAFC",
            "welcome_prompt_bg": "#1F2937",
            "chat_list_item_hover": "#21262D",
        }

    def get_stylesheet(self) -> str:
        c = self.get_colors()
        return f"""
            QMainWindow, QDialog, QWidget {{
                background-color: {c['bg_primary']};
                color: {c['text_primary']};
                font-family: 'Inter', 'Segoe UI', -apple-system, sans-serif;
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
                border-radius: 12px;
                padding: 10px 16px;
                font-size: 14px;
                selection-background-color: {c['accent']};
                selection-color: #ffffff;
            }}
            QTextEdit:focus, QPlainTextEdit:focus, QLineEdit:focus {{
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
