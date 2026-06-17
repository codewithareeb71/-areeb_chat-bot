from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QTabWidget, QWidget, QComboBox, QSpinBox,
    QCheckBox, QLineEdit, QMessageBox,
)
from PyQt6.QtCore import Qt
from ui.theme_manager import ThemeManager
from settings.settings_manager import SettingsManager


class SettingsWindow(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.theme = ThemeManager.get_instance()
        self.settings = SettingsManager()
        self._setup_ui()
        self._load_settings()

    def _setup_ui(self):
        c = self.theme.get_colors()
        self.setWindowTitle("Settings")
        self.setMinimumSize(520, 520)
        self.setStyleSheet(f"QDialog {{ background: {c['bg_primary']}; }}")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(16)

        header = QHBoxLayout()
        title = QLabel("Settings")
        title.setStyleSheet(f"font-size: 22px; font-weight: 700; color: {c['text_primary']}; background: transparent;")
        header.addWidget(title)
        header.addStretch()

        close_btn = QPushButton("✕")
        close_btn.setFixedSize(32, 32)
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent; border: none; border-radius: 16px;
                font-size: 14px; color: {c['text_muted']};
            }}
            QPushButton:hover {{ background: {c['hover']}; color: {c['text_primary']}; }}
        """)
        close_btn.clicked.connect(self.close)
        header.addWidget(close_btn)
        layout.addLayout(header)

        tabs = QTabWidget()
        tabs.setStyleSheet(f"""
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
            QTabBar::tab:hover {{ color: {c['text_primary']}; }}
            QTabBar::tab:selected {{
                color: {c['accent']};
                border-bottom: 2px solid {c['accent']};
            }}
        """)

        tabs.addTab(self._create_general_tab(), "General")
        tabs.addTab(self._create_ai_tab(), "AI Models")
        tabs.addTab(self._create_appearance_tab(), "Appearance")
        tabs.addTab(self._create_about_tab(), "About")

        layout.addWidget(tabs)

    def _section_label(self, text: str, c: dict) -> QLabel:
        lbl = QLabel(text)
        lbl.setStyleSheet(f"font-size: 13px; font-weight: 500; color: {c['text_secondary']}; background: transparent;")
        return lbl

    def _create_general_tab(self) -> QWidget:
        c = self.theme.get_colors()
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(12)
        layout.setContentsMargins(8, 16, 8, 8)

        layout.addWidget(self._section_label("Ollama Host", c))
        self.ollama_host = QLineEdit()
        self.ollama_host.setPlaceholderText("http://localhost:11434")
        layout.addWidget(self.ollama_host)

        layout.addWidget(self._section_label("Language", c))
        self.language_combo = QComboBox()
        self.language_combo.addItems(["en", "es", "fr", "de", "zh", "ja"])
        layout.addWidget(self.language_combo)

        layout.addSpacing(8)
        self.auto_save = QCheckBox("Auto-save conversations")
        layout.addWidget(self.auto_save)
        self.enter_send = QCheckBox("Enter to send message")
        layout.addWidget(self.enter_send)
        self.show_timestamps = QCheckBox("Show message timestamps")
        layout.addWidget(self.show_timestamps)
        self.animations = QCheckBox("Enable animations")
        layout.addWidget(self.animations)

        layout.addStretch()
        return page

    def _create_ai_tab(self) -> QWidget:
        c = self.theme.get_colors()
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(12)
        layout.setContentsMargins(8, 16, 8, 8)

        layout.addWidget(self._section_label("Default Model", c))
        self.default_model = QComboBox()
        from database.database import DatabaseManager
        db = DatabaseManager()
        models = db.fetch_all("SELECT name, display_name FROM ai_models WHERE is_available = 1")
        for m in models:
            self.default_model.addItem(m["display_name"], m["name"])
        layout.addWidget(self.default_model)

        layout.addWidget(self._section_label("Temperature", c))
        self.temperature = QSpinBox()
        self.temperature.setRange(0, 100)
        self.temperature.setSuffix("%")
        layout.addWidget(self.temperature)

        layout.addWidget(self._section_label("Max Tokens", c))
        self.max_tokens = QSpinBox()
        self.max_tokens.setRange(128, 8192)
        self.max_tokens.setSingleStep(128)
        layout.addWidget(self.max_tokens)

        layout.addSpacing(8)
        self.memory_enabled = QCheckBox("Enable memory")
        layout.addWidget(self.memory_enabled)
        self.auto_extract = QCheckBox("Auto-extract memories")
        layout.addWidget(self.auto_extract)

        layout.addStretch()
        return page

    def _create_appearance_tab(self) -> QWidget:
        c = self.theme.get_colors()
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(12)
        layout.setContentsMargins(8, 16, 8, 8)

        layout.addWidget(self._section_label("Theme", c))
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["dark", "light"])

        def on_theme_change():
            self.settings.set("theme", self.theme_combo.currentText())
            self.theme.set_theme(self.theme_combo.currentText())

        self.theme_combo.currentTextChanged.connect(on_theme_change)
        layout.addWidget(self.theme_combo)

        layout.addWidget(self._section_label("Font Size", c))
        self.font_size = QSpinBox()
        self.font_size.setRange(10, 24)
        layout.addWidget(self.font_size)

        layout.addWidget(self._section_label("Font Family", c))
        self.font_family = QLineEdit()
        self.font_family.setPlaceholderText("Segoe UI")
        layout.addWidget(self.font_family)

        layout.addStretch()
        return page

    def _create_about_tab(self) -> QWidget:
        c = self.theme.get_colors()
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(8)

        title = QLabel("Miti_Chat AI")
        title.setStyleSheet(f"font-size: 28px; font-weight: 800; color: {c['text_primary']}; background: transparent;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        version = QLabel(f"Version {self.settings.get('version', '1.0.0')}")
        version.setAlignment(Qt.AlignmentFlag.AlignCenter)
        version.setStyleSheet(f"font-size: 14px; color: {c['text_secondary']}; background: transparent;")
        layout.addWidget(version)

        desc = QLabel(
            "A professional AI chatbot powered by Ollama and Llama 3.\n"
            "Built with Python and PyQt6."
        )
        desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        desc.setWordWrap(True)
        desc.setStyleSheet(f"font-size: 13px; color: {c['text_muted']}; background: transparent;")
        layout.addWidget(desc)

        layout.addSpacing(16)

        tech_label = QLabel("Technologies: Python • PyQt6 • Ollama • SQLite")
        tech_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        tech_label.setStyleSheet(f"font-size: 12px; color: {c['text_secondary']}; background: transparent;")
        layout.addWidget(tech_label)

        layout.addStretch()
        return page

    def _load_settings(self):
        self.ollama_host.setText(self.settings.get("ollama_host", "http://localhost:11434"))

        lang = self.settings.get("language", "en")
        idx = self.language_combo.findText(lang)
        if idx >= 0:
            self.language_combo.setCurrentIndex(idx)

        self.auto_save.setChecked(self.settings.get("auto_save", True))
        self.enter_send.setChecked(self.settings.get("enter_to_send", True))
        self.show_timestamps.setChecked(self.settings.get("show_timestamps", True))
        self.animations.setChecked(self.settings.get("animations_enabled", True))

        model = self.settings.get("default_model", "llama3")
        for i in range(self.default_model.count()):
            if self.default_model.itemData(i) == model:
                self.default_model.setCurrentIndex(i)
                break

        self.temperature.setValue(int(self.settings.get("temperature", 0.7) * 100))
        self.max_tokens.setValue(self.settings.get("max_tokens", 2048))
        self.memory_enabled.setChecked(self.settings.get("memory_enabled", True))
        self.auto_extract.setChecked(self.settings.get("auto_extract_memories", True))

        theme = self.settings.get("theme", "dark")
        idx = self.theme_combo.findText(theme)
        if idx >= 0:
            self.theme_combo.setCurrentIndex(idx)

        self.font_size.setValue(self.settings.get("font_size", 14))
        self.font_family.setText(self.settings.get("font_family", "Segoe UI"))

    def closeEvent(self, event):
        self.settings.set("ollama_host", self.ollama_host.text())
        self.settings.set("language", self.language_combo.currentText())
        self.settings.set("auto_save", self.auto_save.isChecked())
        self.settings.set("enter_to_send", self.enter_send.isChecked())
        self.settings.set("show_timestamps", self.show_timestamps.isChecked())
        self.settings.set("animations_enabled", self.animations.isChecked())
        self.settings.set("default_model", self.default_model.currentData() or "llama3")
        self.settings.set("temperature", self.temperature.value() / 100.0)
        self.settings.set("max_tokens", self.max_tokens.value())
        self.settings.set("memory_enabled", self.memory_enabled.isChecked())
        self.settings.set("auto_extract_memories", self.auto_extract.isChecked())
        self.settings.set("theme", self.theme_combo.currentText())
        self.settings.set("font_size", self.font_size.value())
        self.settings.set("font_family", self.font_family.text())
        super().closeEvent(event)
