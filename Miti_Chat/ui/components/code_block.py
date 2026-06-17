import html
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTextEdit, QFrame, QApplication,
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFont, QTextCursor
from ui.theme_manager import ThemeManager


class CodeBlockWidget(QFrame):
    def __init__(self, code: str, language: str = "", parent=None):
        super().__init__(parent)
        self.code = code
        self.language = language or "text"
        self.theme = ThemeManager.get_instance()
        self._setup_ui()

    def _setup_ui(self):
        colors = self.theme.get_colors()

        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setStyleSheet(
            f"""
            CodeBlockWidget {{
                background: {colors['code_bg']};
                border: 1px solid {colors['border']};
                border-radius: 8px;
                margin: 8px 0;
            }}
            """
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        header = QWidget()
        header.setStyleSheet(
            f"background: {colors['bg_tertiary']}; border-radius: 8px 8px 0 0;"
        )
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(12, 6, 12, 6)

        lang_label = QLabel(self.language.upper() if self.language else "CODE")
        lang_label.setStyleSheet(
            f"font-size: 11px; font-weight: 700; color: {colors['text_muted']}; "
            f"letter-spacing: 1px; background: transparent;"
        )
        header_layout.addWidget(lang_label)
        header_layout.addStretch()

        copy_btn = QPushButton("📋 Copy")
        copy_btn.setStyleSheet(
            f"""
            QPushButton {{
                background: transparent;
                border: 1px solid {colors['border']};
                border-radius: 4px;
                color: {colors['text_secondary']};
                font-size: 11px;
                padding: 2px 10px;
                min-height: 22px;
            }}
            QPushButton:hover {{
                background: {colors['hover']};
                color: {colors['text_primary']};
            }}
            """
        )
        copy_btn.clicked.connect(self._copy_code)
        header_layout.addWidget(copy_btn)

        layout.addWidget(header)

        code_edit = QTextEdit()
        code_edit.setPlainText(self.code.rstrip("\n"))
        code_edit.setReadOnly(True)
        code_edit.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        code_edit.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        code_edit.setStyleSheet(
            f"""
            QTextEdit {{
                background: {colors['code_bg']};
                color: {colors['text_primary']};
                border: none;
                border-radius: 0 0 8px 8px;
                padding: 12px;
                font-size: 13px;
            }}
            """
        )

        font = QFont("Cascadia Code", 10)
        font.setStyleHint(QFont.StyleHint.Monospace)
        code_edit.setFont(font)

        doc_height = code_edit.document().lineCount() * 20 + 30
        code_edit.setMinimumHeight(min(doc_height, 60))
        code_edit.setMaximumHeight(min(doc_height, 500))

        layout.addWidget(code_edit)

    def _copy_code(self):
        clipboard = QApplication.clipboard()
        clipboard.setText(self.code)
