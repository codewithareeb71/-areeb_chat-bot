from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTextEdit, QPushButton,
    QLabel, QFrame, QSplitter, QTreeWidget, QTreeWidgetItem,
    QComboBox, QTabWidget, QFileDialog, QMessageBox, QSizePolicy,
)
from PyQt6.QtCore import Qt, pyqtSignal, QProcess
from PyQt6.QtGui import QFont, QSyntaxHighlighter, QTextCharFormat, QColor
from ui.theme_manager import ThemeManager
from typing import Optional
import sys
import io
import contextlib


class PythonHighlighter(QSyntaxHighlighter):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._rules = []

        keyword_format = QTextCharFormat()
        keyword_format.setForeground(QColor("#c678dd"))
        keyword_format.setFontWeight(QFont.Weight.Bold)
        keywords = [
            "and", "as", "assert", "async", "await", "break", "class",
            "continue", "def", "del", "elif", "else", "except", "False",
            "finally", "for", "from", "global", "if", "import", "in",
            "is", "lambda", "None", "nonlocal", "not", "or", "pass",
            "raise", "return", "True", "try", "while", "with", "yield",
        ]
        for kw in keywords:
            self._rules.append((rf"\b{kw}\b", keyword_format))

        string_format = QTextCharFormat()
        string_format.setForeground(QColor("#98c379"))
        self._rules.append((r'"[^"]*"', string_format))
        self._rules.append((r"'[^']*'", string_format))

        comment_format = QTextCharFormat()
        comment_format.setForeground(QColor("#7f848e"))
        comment_format.setFontItalic(True)
        self._rules.append((r"#.*$", comment_format))

        decorator_format = QTextCharFormat()
        decorator_format.setForeground(QColor("#e5c07b"))
        self._rules.append((r"@\w+", decorator_format))

        number_format = QTextCharFormat()
        number_format.setForeground(QColor("#d19a66"))
        self._rules.append((r"\b[0-9]+\b", number_format))

        self._rules.append((r"self\b", keyword_format))
        self._rules.append((r"cls\b", keyword_format))

    def highlightBlock(self, text: str):
        import re
        for pattern, fmt in self._rules:
            for match in re.finditer(pattern, text):
                start = match.start()
                length = match.end() - start
                self.setFormat(start, length, fmt)


class CodeEditor(QTextEdit):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.theme = ThemeManager.get_instance()
        self.highlighter = PythonHighlighter(self.document())
        self._setup_ui()

    def _setup_ui(self):
        colors = self.theme.get_colors()
        self.setStyleSheet(
            f"""
            QTextEdit {{
                background: {colors['code_bg']};
                color: {colors['text_primary']};
                border: none;
                padding: 16px;
                font-size: 14px;
            }}
            """
        )
        font = QFont("Cascadia Code", 12)
        font.setStyleHint(QFont.StyleHint.Monospace)
        self.setFont(font)
        self.setTabStopDistance(4 * self.fontMetrics().horizontalAdvance(" "))


class WorkspaceWidget(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.theme = ThemeManager.get_instance()
        self._setup_ui()

    def _setup_ui(self):
        colors = self.theme.get_colors()
        self.setStyleSheet(f"background: {colors['bg_primary']};")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        header = QFrame()
        header.setFixedHeight(48)
        header.setStyleSheet(
            f"background: {colors['bg_primary']}; border-bottom: 1px solid {colors['border']};"
        )
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(16, 8, 16, 8)

        title = QLabel("💻  AI Workspace")
        title.setStyleSheet(
            f"font-size: 15px; font-weight: 600; color: {colors['text_primary']};"
        )
        header_layout.addWidget(title)
        header_layout.addStretch()

        run_btn = QPushButton("▶ Run")
        run_btn.setStyleSheet(
            f"""
            QPushButton {{
                background: {colors['success']};
                border: none;
                border-radius: 6px;
                padding: 6px 16px;
                font-size: 13px;
                font-weight: 600;
                color: {colors['bg_primary']};
            }}
            QPushButton:hover {{
                opacity: 0.9;
            }}
            """
        )
        run_btn.clicked.connect(self._run_code)
        header_layout.addWidget(run_btn)

        clear_btn = QPushButton("Clear")
        clear_btn.setObjectName("secondaryBtn")
        clear_btn.clicked.connect(self._clear_output)
        header_layout.addWidget(clear_btn)

        layout.addWidget(header)

        splitter = QSplitter(Qt.Orientation.Vertical)

        code_container = QFrame()
        code_layout = QVBoxLayout(code_container)
        code_layout.setContentsMargins(0, 0, 0, 0)

        self.code_editor = CodeEditor()
        self.code_editor.setPlaceholderText(
            "# Write your Python code here...\nprint('Hello, Miti_Chat!')\n"
        )
        code_layout.addWidget(self.code_editor)

        splitter.addWidget(code_container)

        output_container = QFrame()
        output_layout = QVBoxLayout(output_container)
        output_layout.setContentsMargins(0, 0, 0, 0)
        output_layout.setSpacing(0)

        output_header = QFrame()
        output_header.setFixedHeight(32)
        output_header.setStyleSheet(
            f"background: {colors['bg_secondary']}; border-top: 1px solid {colors['border']};"
        )
        output_header_layout = QHBoxLayout(output_header)
        output_header_layout.setContentsMargins(12, 4, 12, 4)

        output_label = QLabel("Output")
        output_label.setStyleSheet(
            f"font-size: 12px; font-weight: 600; color: {colors['text_muted']};"
        )
        output_header_layout.addWidget(output_label)
        output_header_layout.addStretch()

        clear_output_btn = QPushButton("✕")
        clear_output_btn.setFixedSize(20, 20)
        clear_output_btn.setStyleSheet(
            f"QPushButton {{ background: transparent; border: none; font-size: 12px; color: {colors['text_muted']}; }}"
        )
        clear_output_btn.clicked.connect(self._clear_output)
        output_header_layout.addWidget(clear_output_btn)

        output_layout.addWidget(output_header)

        self.output_text = QTextEdit()
        self.output_text.setReadOnly(True)
        self.output_text.setStyleSheet(
            f"""
            QTextEdit {{
                background: {colors['bg_tertiary']};
                color: {colors['text_primary']};
                border: none;
                padding: 12px;
                font-size: 13px;
            }}
            """
        )
        font = QFont("Cascadia Code", 11)
        font.setStyleHint(QFont.StyleHint.Monospace)
        self.output_text.setFont(font)
        output_layout.addWidget(self.output_text)

        splitter.addWidget(output_container)
        splitter.setSizes([400, 200])

        layout.addWidget(splitter)

    def _run_code(self):
        code = self.code_editor.toPlainText()
        if not code.strip():
            return

        self.output_text.clear()
        self.output_text.append("Running...\n")

        output_buffer = io.StringIO()
        error_buffer = io.StringIO()

        try:
            with contextlib.redirect_stdout(output_buffer), contextlib.redirect_stderr(error_buffer):
                exec(code, {"__builtins__": __builtins__})

            stdout = output_buffer.getvalue()
            stderr = error_buffer.getvalue()

            if stdout:
                self.output_text.append(stdout)
            if stderr:
                self.output_text.append(f"⚠️ Warnings/Errors:\n{stderr}")

            if not stdout and not stderr:
                self.output_text.append("Code executed successfully (no output)")

        except Exception as e:
            self.output_text.append(f"❌ Error:\n{str(e)}")

        self.output_text.append("\n" + "─" * 40)
        self.output_text.append("Done.")

    def _clear_output(self):
        self.output_text.clear()

    def set_code(self, code: str):
        self.code_editor.setPlainText(code)

    def get_code(self) -> str:
        return self.code_editor.toPlainText()
