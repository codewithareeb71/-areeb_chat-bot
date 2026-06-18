from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTextEdit, QPushButton,
    QScrollArea, QLabel, QFrame, QFileDialog, QComboBox, QSizePolicy,
    QGraphicsOpacityEffect, QDialog,
)
from PyQt6.QtCore import Qt, pyqtSignal, QThread, QTimer, QPropertyAnimation, QEasingCurve, QPoint
from PyQt6.QtGui import QFont, QDragEnterEvent, QDropEvent
from ui.theme_manager import ThemeManager
from ui.components.chat_bubble import ChatBubble
from ui.components.typing_indicator import TypingIndicator
from ai.ollama_client import OllamaClient, OllamaConnection
from ai.context_engine import ContextEngine
from memory.memory_manager import MemoryManager
from auth.auth_manager import AuthManager
from services.file_service import FileService
from database.database import DatabaseManager
from typing import List, Dict, Any, Optional


class GenerateThread(QThread):
    token = pyqtSignal(str)
    done = pyqtSignal(str)
    fail = pyqtSignal(str)

    def __init__(self, ollama: OllamaClient, model: str, messages: list):
        super().__init__()
        self.ollama = ollama
        self.model = model
        self.messages = messages
        self._cancel = False

    def run(self):
        try:
            tokens = []
            for chunk in self.ollama.generate_stream(self.model, self.messages):
                if self._cancel:
                    return
                if chunk.startswith("Error:"):
                    self.fail.emit(chunk[6:].strip())
                    return
                tokens.append(chunk)
                self.token.emit(chunk)
            content = "".join(tokens).strip()
            if content:
                self.done.emit(content)
            else:
                self.fail.emit("The model returned an empty response")
        except Exception as e:
            self.fail.emit(str(e))

    def cancel(self):
        self._cancel = True


class ConfirmDialog(QDialog):
    def __init__(self, title: str, message: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setFixedSize(380, 170)
        self.setModal(True)

        colors = ThemeManager.get_instance().get_colors()
        self.setStyleSheet(f"background: {colors['bg_secondary']}; border-radius: 12px;")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 18)
        layout.setSpacing(14)

        title_label = QLabel(title)
        title_label.setStyleSheet(
            f"font-size: 17px; font-weight: 700; color: {colors['text_primary']}; background: transparent;"
        )
        layout.addWidget(title_label)

        msg_label = QLabel(message)
        msg_label.setWordWrap(True)
        msg_label.setStyleSheet(
            f"font-size: 13px; color: {colors['text_secondary']}; background: transparent;"
        )
        layout.addWidget(msg_label)

        layout.addStretch()

        btns = QHBoxLayout()
        btns.addStretch()

        cancel_btn = QPushButton("Cancel")
        cancel_btn.setFixedSize(100, 36)
        cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        cancel_btn.setStyleSheet(f"""
            QPushButton {{
                background: {colors['button_secondary_bg']}; border: 1px solid {colors['border']};
                border-radius: 10px; font-size: 13px; font-weight: 500;
                color: {colors['text_primary']};
            }}
            QPushButton:hover {{ background: {colors['hover']}; }}
        """)
        cancel_btn.clicked.connect(self.reject)
        btns.addWidget(cancel_btn)

        confirm_btn = QPushButton("Confirm")
        confirm_btn.setFixedSize(120, 36)
        confirm_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        confirm_btn.setStyleSheet(f"""
            QPushButton {{
                background: {colors['accent']}; border: none;
                border-radius: 10px; font-size: 13px; font-weight: 600; color: #ffffff;
            }}
            QPushButton:hover {{ background: {colors['accent_hover']}; }}
        """)
        confirm_btn.clicked.connect(self.accept)
        btns.addWidget(confirm_btn)

        layout.addLayout(btns)



class ChatWidget(QFrame):
    chat_title_changed = pyqtSignal(str)
    new_chat_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.theme = ThemeManager.get_instance()
        self.ollama = OllamaClient()
        self.conn = OllamaConnection(self)
        self.context_engine = ContextEngine()
        self.memory_manager = MemoryManager()
        self.auth = AuthManager()
        self.file_service = FileService()
        self.db = DatabaseManager()

        self._current_chat_id: Optional[int] = None
        self._messages: List[Dict[str, Any]] = []
        self._gen: Optional[GenerateThread] = None
        self._streaming_bubble: Optional[ChatBubble] = None
        self._streaming_content = ""
        self._is_generating = False
        self._send_model = "llama3"
        self._send_text = ""
        self._send_user = None

        self.conn.status_changed.connect(self._on_conn_status)
        self.conn.models_updated.connect(self._on_models_updated)
        self.theme.theme_changed.connect(self._on_theme_changed)

        self._setup_ui()
        QTimer.singleShot(2000, self._check_ollama)

    def _on_theme_changed(self):
        colors = self.theme.get_colors()
        self.setStyleSheet(f"background: {colors['bg_secondary']};")
        self._scroll.setStyleSheet(
            f"QScrollArea {{ background: {colors['bg_secondary']}; border: none; }}"
        )
        self._scroll_content.setStyleSheet(f"background: {colors['bg_secondary']};")

        self._send_btn.setStyleSheet(f"""
            QPushButton {{
                background: {colors['accent']}; border: none; border-radius: 22px;
                font-size: 18px; color: #ffffff;
            }}
            QPushButton:hover {{ background: {colors['accent_hover']}; }}
            QPushButton:pressed {{ background: {colors['accent']}; }}
            QPushButton:disabled {{ background: {colors['bg_tertiary']}; color: {colors['text_muted']}; }}
        """)
        self._input.setStyleSheet(f"""
            QTextEdit {{
                background: {colors['input_bg']}; border: 1.5px solid {colors['border']};
                border-radius: 14px; padding: 12px 18px;
                font-size: 15px; color: {colors['text_primary']};
                selection-background-color: {colors['accent']};
            }}
            QTextEdit:focus {{ border: 1.5px solid {colors['accent']}; }}
        """)
        self._input_container.setStyleSheet(f"""
            QFrame {{
                background: rgba(13,17,23,0.85);
                border-top: 1px solid {colors['border']};
            }}
        """)
    # ── UI Setup ──

    def _setup_ui(self):
        colors = self.theme.get_colors()
        self.setAcceptDrops(True)
        self.setStyleSheet(f"background: {colors['bg_secondary']};")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self._header = self._build_header(colors)
        layout.addWidget(self._header)

        self._banner = QFrame()
        self._banner.setVisible(False)
        self._banner.setFixedHeight(44)
        b_layout = QHBoxLayout(self._banner)
        b_layout.setContentsMargins(20, 0, 12, 0)
        self._banner_label = QLabel()
        self._banner_label.setStyleSheet("font-size: 12px; font-weight: 600; background: transparent;")
        b_layout.addWidget(self._banner_label)
        b_layout.addStretch()
        self._retry_btn = QPushButton("Retry")
        self._retry_btn.setFixedSize(60, 28)
        self._retry_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._retry_btn.setStyleSheet(
            f"QPushButton {{ background: rgba(255,255,255,0.15); border: 1px solid rgba(255,255,255,0.3); "
            f"border-radius: 14px; font-size: 11px; font-weight: 600; color: white; }}"
            f"QPushButton:hover {{ background: rgba(255,255,255,0.25); }}"
        )
        self._retry_btn.clicked.connect(self._retry_connection)
        b_layout.addWidget(self._retry_btn)
        layout.addWidget(self._banner)

        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self._scroll.setStyleSheet(
            f"QScrollArea {{ background: {colors['bg_secondary']}; border: none; }}"
        )

        self._scroll_content = QWidget()
        self._scroll_content.setStyleSheet(f"background: {colors['bg_secondary']};")
        self._chat_layout = QVBoxLayout(self._scroll_content)
        self._chat_layout.setContentsMargins(0, 0, 0, 16)
        self._chat_layout.setSpacing(2)
        self._chat_layout.addStretch()

        self._scroll.setWidget(self._scroll_content)
        layout.addWidget(self._scroll, 1)

        self._create_welcome(colors)
        self._build_input(colors, layout)

    def _build_header(self, colors):
        header = QFrame()
        header.setFixedHeight(60)
        header.setStyleSheet(
            f"background: {colors['bg_primary']}; border-bottom: 1px solid {colors['border']};"
        )
        hl = QHBoxLayout(header)
        hl.setContentsMargins(20, 6, 20, 6)

        left = QHBoxLayout()
        left.setSpacing(12)

        avatar_frame = QFrame()
        avatar_frame.setFixedSize(38, 38)
        avatar_frame.setStyleSheet(f"background: {colors['accent']}; border-radius: 12px;")
        avatar_label = QLabel("M")
        avatar_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        avatar_label.setStyleSheet("font-size: 18px; font-weight: 700; color: #ffffff; background: transparent;")
        av_layout = QVBoxLayout(avatar_frame)
        av_layout.setContentsMargins(0, 0, 0, 0)
        av_layout.addWidget(avatar_label)
        left.addWidget(avatar_frame)

        title_col = QVBoxLayout()
        title_col.setSpacing(0)

        self._title_label = QLabel("Miti Chat")
        self._title_label.setStyleSheet(
            f"font-weight: 700; font-size: 18px; color: {colors['text_primary']}; background: transparent;"
        )
        title_col.addWidget(self._title_label)

        status_row = QHBoxLayout()
        status_row.setSpacing(6)
        self._status_dot = QLabel()
        self._status_dot.setFixedSize(7, 7)
        self._status_dot.setStyleSheet(f"background: {colors['text_muted']}; border-radius: 3px;")
        status_row.addWidget(self._status_dot)

        self._status_text = QLabel("Checking...")
        self._status_text.setStyleSheet(
            f"font-size: 12px; color: {colors['text_muted']}; background: transparent;"
        )
        status_row.addWidget(self._status_text)
        status_row.addStretch()
        title_col.addLayout(status_row)

        left.addLayout(title_col)
        hl.addLayout(left)
        hl.addStretch()

        self._model_combo = QComboBox()
        self._model_combo.setMinimumWidth(140)
        self._model_combo.setPlaceholderText("Model")
        self._model_combo.setStyleSheet(f"""
            QComboBox {{
                background: {colors['input_bg']}; border: 1px solid {colors['border']};
                border-radius: 8px; padding: 4px 10px; font-size: 12px;
                color: {colors['text_secondary']}; min-height: 20px;
            }}
            QComboBox::drop-down {{ border: none; width: 20px; }}
            QComboBox:hover {{ border: 1px solid {colors['accent']}; }}
            QComboBox QAbstractItemView {{
                background: {colors['bg_secondary']}; color: {colors['text_primary']};
                border: 1px solid {colors['border']}; border-radius: 8px;
                selection-background-color: {colors['accent_light']}; padding: 4px;
            }}
        """)
        self._model_combo.currentIndexChanged.connect(self._on_model_changed)
        hl.addWidget(self._model_combo)
        hl.addSpacing(6)

        self._refresh_btn = self._header_btn("🔄", "Refresh Conversation")
        self._refresh_btn.clicked.connect(self._refresh_chat)
        hl.addWidget(self._refresh_btn)

        self._new_chat_btn = self._header_btn("＋", "New Chat")
        self._new_chat_btn.clicked.connect(self._new_chat)
        hl.addWidget(self._new_chat_btn)

        return header

    def _header_btn(self, text: str, tip: str) -> QPushButton:
        colors = self.theme.get_colors()
        btn = QPushButton(text)
        btn.setToolTip(tip)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setFixedSize(36, 36)
        btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent; border: 1px solid {colors['border']};
                border-radius: 10px; font-size: 15px; color: {colors['text_secondary']};
            }}
            QPushButton:hover {{
                background: {colors['hover']}; border-color: {colors['accent']};
                color: {colors['text_primary']};
            }}
        """)
        return btn

    def _build_input(self, colors, layout):
        self._input_container = QFrame()
        self._input_container.setStyleSheet(
            f"background: rgba(13,17,23,0.85); border-top: 1px solid {colors['border']};"
        )
        inner = QVBoxLayout(self._input_container)
        inner.setContentsMargins(0, 0, 0, 0)
        inner.setSpacing(0)

        row = QHBoxLayout()
        row.setContentsMargins(24, 8, 24, 10)
        row.setSpacing(8)

        input_wrapper = QHBoxLayout()
        input_wrapper.setSpacing(10)
        input_wrapper.setContentsMargins(0, 0, 0, 0)

        self._file_btn = QPushButton("📎")
        self._file_btn.setFixedSize(44, 44)
        self._file_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._file_btn.setToolTip("Attach file")
        self._file_btn.setStyleSheet(f"""
            QPushButton {{
                background: {colors['input_bg']}; border: 1.5px solid {colors['border']};
                border-radius: 22px; font-size: 16px; color: {colors['text_muted']};
            }}
            QPushButton:hover {{ background: {colors['hover']}; border-color: {colors['accent']}; }}
        """)
        self._file_btn.clicked.connect(self._attach_file)
        input_wrapper.addWidget(self._file_btn)

        self._input = QTextEdit()
        self._input.setPlaceholderText("Message Miti Chat...")
        self._input.setFixedHeight(48)
        self._input.setMinimumHeight(48)
        self._input.setMaximumHeight(150)
        self._input.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self._input.setStyleSheet(f"""
            QTextEdit {{
                background: {colors['input_bg']}; border: 1.5px solid {colors['border']};
                border-radius: 14px; padding: 12px 18px;
                font-size: 15px; color: {colors['text_primary']};
                selection-background-color: {colors['accent']};
            }}
            QTextEdit:focus {{ border: 1.5px solid {colors['accent']}; }}
        """)
        self._input.textChanged.connect(self._auto_resize)
        self._input.installEventFilter(self)
        input_wrapper.addWidget(self._input, 1)

        self._send_btn = QPushButton("➤")
        self._send_btn.setFixedSize(46, 46)
        self._send_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._send_btn.setToolTip("Send (Enter)")
        self._send_btn.setStyleSheet(f"""
            QPushButton {{
                background: {colors['accent']}; border: none; border-radius: 23px;
                font-size: 18px; color: #ffffff;
            }}
            QPushButton:hover {{ background: {colors['accent_hover']}; }}
            QPushButton:pressed {{ background: {colors['accent']}; }}
            QPushButton:disabled {{ background: {colors['bg_tertiary']}; color: {colors['text_muted']}; }}
        """)
        self._send_btn.clicked.connect(self._send)
        input_wrapper.addWidget(self._send_btn)

        row.addLayout(input_wrapper)
        inner.addLayout(row)

        tools_row = QHBoxLayout()
        tools_row.setContentsMargins(24, 0, 24, 10)
        tools_row.setSpacing(6)

        export_btn = self._tool_btn("📥  Export Chat", "Export this conversation")
        export_btn.clicked.connect(self._export_chat)
        tools_row.addWidget(export_btn)

        clear_btn = self._tool_btn("🗑  Clear Chat", "Clear all messages")
        clear_btn.clicked.connect(self._clear_conversation)
        tools_row.addWidget(clear_btn)

        download_btn = self._tool_btn("📄  Download History", "Download chat history")
        download_btn.clicked.connect(self._download_history)
        tools_row.addWidget(download_btn)

        tools_row.addStretch()

        hint = QLabel("Miti_Chat may produce inaccurate information. Verify important facts.")
        hint.setStyleSheet(
            f"font-size: 11px; color: {colors['text_muted']}; background: transparent;"
        )
        tools_row.addWidget(hint)

        inner.addLayout(tools_row)

        layout.addWidget(self._input_container)

    def _tool_btn(self, text: str, tip: str) -> QPushButton:
        colors = self.theme.get_colors()
        btn = QPushButton(text)
        btn.setToolTip(tip)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setFixedHeight(30)
        btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent; border: 1px solid {colors['border']};
                border-radius: 8px; padding: 4px 12px; font-size: 11px;
                color: {colors['text_muted']};
            }}
            QPushButton:hover {{
                background: {colors['hover']};
                border-color: {colors['accent']};
                color: {colors['text_primary']};
            }}
        """)
        return btn

    def _create_welcome(self, colors):
        w = QFrame()
        w.setStyleSheet("background: transparent;")
        wl = QVBoxLayout(w)
        wl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        wl.setContentsMargins(40, 30, 40, 30)
        wl.setSpacing(12)

        icon = QLabel("🤖")
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon.setStyleSheet("font-size: 52px; background: transparent;")
        wl.addWidget(icon)

        title = QLabel("How can I help you today?")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet(
            f"font-size: 24px; font-weight: 700; color: {colors['text_primary']}; background: transparent;"
        )
        wl.addWidget(title)

        desc = QLabel("Your intelligent AI assistant — ask me anything")
        desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        desc.setStyleSheet(
            f"font-size: 14px; color: {colors['text_secondary']}; background: transparent;"
        )
        wl.addWidget(desc)
        wl.addSpacing(16)

        grid = QHBoxLayout()
        grid.setAlignment(Qt.AlignmentFlag.AlignCenter)
        grid.setSpacing(8)

        prompts = [
            ("💪  Create a workout plan", "Create a 4-day workout split for muscle building"),
            ("🥗  Create a meal plan", "Create a healthy meal plan for weight loss"),
            ("🏋  Explain gym equipment", "What gym equipment do I need for home training?"),
            ("📅  Membership information", "Tell me about gym membership plans and pricing"),
            ("📊  Fitness progress help", "How do I track my fitness progress effectively?"),
        ]
        for display, action_text in prompts:
            btn = QPushButton(display)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setStyleSheet(f"""
                QPushButton {{
                    background: {colors['welcome_prompt_bg']}; border: 1px solid {colors['border']};
                    border-radius: 10px; padding: 10px 16px; font-size: 13px;
                    color: {colors['text_primary']};
                }}
                QPushButton:hover {{
                    background: {colors['hover']}; border-color: {colors['accent']};
                }}
            """)
            btn.clicked.connect(lambda checked, t=action_text: self._suggest(t))
            grid.addWidget(btn)

        wl.addLayout(grid)
        self._welcome = w
        self._chat_layout.insertWidget(0, self._welcome)

    # ── Connection ──

    def _retry_connection(self):
        self._banner_label.setText("⏳  Checking Ollama...")
        self._retry_btn.setEnabled(False)
        self.conn.check_now()
        QTimer.singleShot(3000, self._check_ollama)

    def _check_ollama(self):
        if self.conn.status == "connected":
            self._set_online()
        elif self.conn.status == "checking":
            QTimer.singleShot(2000, self._check_ollama)
        else:
            self._set_offline(self.conn.status)

    def _on_conn_status(self, status: str):
        if status == "connected":
            self._set_online()
        else:
            self._set_offline(status)

    def _on_models_updated(self, models: list):
        self._model_combo.blockSignals(True)
        self._model_combo.clear()
        if models:
            for m in models:
                self._model_combo.addItem(m["name"], m["name"])
        else:
            self._model_combo.addItem("No models installed", None)
        self._model_combo.blockSignals(False)

    def _set_online(self):
        colors = self.theme.get_colors()
        self._status_dot.setStyleSheet(f"background: {colors['success']}; border-radius: 3px;")
        self._status_dot.setToolTip("Connected")
        self._status_text.setText("● Online")
        self._status_text.setStyleSheet(
            f"font-size: 12px; color: {colors['success']}; background: transparent; font-weight: 500;"
        )
        self._banner.setVisible(False)
        self._retry_btn.setEnabled(True)

    def _set_offline(self, detail: str = "disconnected"):
        colors = self.theme.get_colors()
        self._status_dot.setStyleSheet(f"background: {colors['error']}; border-radius: 3px;")
        self._status_dot.setToolTip("Offline")
        self._status_text.setText("● Offline")
        self._status_text.setStyleSheet(
            f"font-size: 12px; color: {colors['error']}; background: transparent; font-weight: 500;"
        )
        self._retry_btn.setEnabled(True)
        msgs = {
            "disconnected": "Ollama is not running. Start it with <b>ollama serve</b>.",
            "timeout": "Ollama is not responding. It may still be starting up.",
            "error": "Could not connect to Ollama. Check that it is installed.",
        }
        msg = msgs.get(detail, "Ollama is unavailable.")
        self._banner_label.setText(f"⚠️  {msg}")
        self._banner_label.setStyleSheet(
            f"font-size: 12px; font-weight: 600; background: transparent; color: {colors['bg_primary']};"
        )
        self._banner.setStyleSheet(f"background: {colors['warning']};")
        self._banner.setVisible(True)
        self._model_combo.clear()
        self._model_combo.addItem("Ollama disconnected", None)

    # ── Chat lifecycle ──

    def set_chat(self, chat_id: int, title: str, model: str):
        self._current_chat_id = chat_id
        self._title_label.setText(title)
        idx = self._model_combo.findData(model)
        if idx >= 0:
            self._model_combo.blockSignals(True)
            self._model_combo.setCurrentIndex(idx)
            self._model_combo.blockSignals(False)
        self._load_messages()

    def _load_messages(self):
        self._clear_chat()
        if not self._current_chat_id:
            self._create_welcome(self.theme.get_colors())
            return
        self._messages = self.auth.get_chat_messages(self._current_chat_id)
        if not self._messages:
            self._create_welcome(self.theme.get_colors())
            return
        for msg in self._messages:
            self._add_bubble(msg["content"], msg["role"], msg.get("created_at", ""))

    def _clear_chat(self):
        while self._chat_layout.count():
            item = self._chat_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self._chat_layout.addStretch()
        self._messages = []
        if hasattr(self, "_welcome") and self._welcome:
            self._welcome.setParent(None)
            self._welcome.deleteLater()
            self._welcome = None

    # ── Send / Stream / Display ──

    def _send(self):
        text = self._input.toPlainText().strip()
        if not text or self._is_generating:
            return

        user = self.auth.current_user
        if not user:
            return

        self._is_generating = True
        self._send_btn.setEnabled(False)

        if not self._current_chat_id:
            title = text[:60] + ("..." if len(text) > 60 else "")
            cid = self.auth.create_chat(user["id"], title)
            self._current_chat_id = cid
            self._title_label.setText(title)
            self.chat_title_changed.emit(title)

        self._input.clear()
        self._add_bubble(text, "user")
        self.auth.add_message(self._current_chat_id, "user", text)
        self._show_typing()

        model = "llama3"
        if self._model_combo.currentData():
            model = self._model_combo.currentData()
        chat = self.db.fetch_one("SELECT model FROM chats WHERE id = ?", (self._current_chat_id,))
        if chat and chat.get("model"):
            model = chat["model"]

        self._send_model = model
        self._send_text = text
        self._send_user = user
        QTimer.singleShot(50, self._do_generate)

    def _do_generate(self):
        if not self._send_user or not self._current_chat_id:
            return
        mems = self.memory_manager.get_relevant_memories(self._send_user["id"], self._send_text)
        msgs = self.context_engine.build_messages(
            self._send_text, self._messages,
            user_id=self._send_user["id"],
            memories=mems,
        )

        self._gen = GenerateThread(self.ollama, self._send_model, msgs)
        self._gen.token.connect(self._on_token)
        self._gen.done.connect(self._on_done)
        self._gen.fail.connect(self._on_fail)
        self._gen.start()
        self._send_model = "llama3"
        self._send_text = ""
        self._send_user = None

    def _on_token(self, token: str):
        if self._streaming_bubble is None:
            self._hide_typing()
            self._streaming_content = ""
            self._streaming_bubble = ChatBubble("", "assistant")
            self._streaming_bubble.copy_requested.connect(self._copy_text)
            self._streaming_bubble.regenerate_requested.connect(self._regenerate)
            self._chat_layout.insertWidget(self._chat_layout.count() - 1, self._streaming_bubble)

        self._streaming_content += token
        if not hasattr(self, "_streaming_flush_timer") or self._streaming_flush_timer is None:
            self._streaming_flush_timer = QTimer(self)
            self._streaming_flush_timer.setSingleShot(True)
            self._streaming_flush_timer.timeout.connect(self._flush_streaming)
        self._streaming_flush_timer.start(40)

    def _flush_streaming(self):
        if self._streaming_bubble:
            self._streaming_bubble.update_content(self._streaming_content)
            sb = self._scroll.verticalScrollBar()
            sb.setValue(sb.maximum())

    def _on_done(self, content: str):
        if hasattr(self, "_streaming_flush_timer") and self._streaming_flush_timer:
            self._streaming_flush_timer.stop()
            self._streaming_flush_timer = None
        self._hide_typing()
        if self._streaming_bubble:
            self._streaming_bubble.update_content(content)
            QTimer.singleShot(30, self._scroll_to_bottom)
            self._streaming_bubble = None
            self._streaming_content = ""
        else:
            self._add_bubble(content, "assistant")

        if self._current_chat_id:
            self.auth.add_message(self._current_chat_id, "assistant", content)
            user = self.auth.current_user
            if user:
                self.memory_manager.extract_memories_from_conversation(
                    user["id"], self._messages[-1]["content"] if self._messages else "", content,
                )

        self._end_generation()

    def _on_fail(self, msg: str):
        if hasattr(self, "_streaming_flush_timer") and self._streaming_flush_timer:
            self._streaming_flush_timer.stop()
            self._streaming_flush_timer = None
        self._hide_typing()
        self._streaming_bubble = None
        self._streaming_content = ""
        self._is_generating = False

        err = msg.lower()
        if "connection refused" in err or "max retries" in err or "actively refused" in err:
            friendly = "⚠️ **Cannot reach Ollama**\n\nPlease check:\n1. Ollama is installed\n2. Ollama is running: `ollama serve`\n3. It is accessible at **http://localhost:11434**"
        elif "model does not support image" in err:
            friendly = "⚠️ **Image not supported**\n\nThis model cannot process images. Use a multimodal model like `llava` or `bakllava`."
        elif "not found" in err:
            friendly = f"⚠️ **Model not found**\n\nThe model is not installed. Pull it with:\n```\nollama pull <model-name>\n```"
        else:
            friendly = f"⚠️ **Error**\n```\n{msg}\n```"

        self._add_bubble(friendly, "assistant")
        self._end_generation()

    def _end_generation(self):
        self._is_generating = False
        self._send_btn.setEnabled(True)
        if self._gen:
            self._gen = None

    def _stop(self):
        if self._gen:
            self._gen.cancel()
            self._gen = None
        self._hide_typing()
        self._streaming_bubble = None
        self._streaming_content = ""
        self._is_generating = False
        self._send_btn.setEnabled(True)

    def _regenerate(self):
        self._stop()
        if len(self._messages) < 2:
            return
        last_user = None
        for m in reversed(self._messages):
            if m["role"] == "user":
                last_user = m
                break
        if not last_user:
            return

        while self._chat_layout.count():
            item = self._chat_layout.takeAt(self._chat_layout.count() - 2)
            if item and item.widget():
                w = item.widget()
                if isinstance(w, ChatBubble) and w.role == "assistant":
                    w.deleteLater()
                    break
                w.deleteLater()

        self._messages = [m for m in self._messages if m.get("id") != self._messages[-1].get("id")]
        self._input.setText(last_user["content"])

    def _suggest(self, text: str):
        self._input.setText(text)
        self._send()

    # ── Bubbles ──

    def _add_bubble(self, content: str, role: str, ts: str = ""):
        if hasattr(self, "_welcome") and self._welcome:
            self._welcome.setParent(None)
            self._welcome.deleteLater()
            self._welcome = None

        bubble = ChatBubble(content, role, ts)
        bubble.copy_requested.connect(self._copy_text)
        bubble.regenerate_requested.connect(self._regenerate)
        bubble.edit_requested.connect(self._edit_message)
        bubble.delete_requested.connect(self._delete_message)
        self._chat_layout.insertWidget(self._chat_layout.count() - 1, bubble)

        QTimer.singleShot(50, self._scroll_to_bottom)

    def _scroll_to_bottom(self):
        sb = self._scroll.verticalScrollBar()
        anim = QPropertyAnimation(sb, b"value")
        anim.setDuration(200)
        anim.setStartValue(sb.value())
        anim.setEndValue(sb.maximum())
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        anim.start()

    def _show_typing(self):
        self._indicator = TypingIndicator()
        self._chat_layout.insertWidget(self._chat_layout.count() - 1, self._indicator)

    def _hide_typing(self):
        if hasattr(self, "_indicator") and self._indicator:
            self._indicator.setParent(None)
            self._indicator.deleteLater()
            self._indicator = None

    def _show_banner(self, msg: str):
        colors = self.theme.get_colors()
        self._banner_label.setText(f"⚠️  {msg}")
        self._banner_label.setStyleSheet(
            f"font-size: 12px; font-weight: 600; background: transparent; color: {colors['bg_primary']};"
        )
        self._banner.setStyleSheet(f"background: {colors['warning']};")
        self._banner.setVisible(True)

    def _show_success(self, msg: str):
        colors = self.theme.get_colors()
        self._banner_label.setText(f"✅  {msg}")
        self._banner_label.setStyleSheet(
            "font-size: 12px; font-weight: 600; background: transparent; color: #ffffff;"
        )
        self._banner.setStyleSheet(f"background: {colors['success']};")
        self._banner.setVisible(True)
        QTimer.singleShot(3000, lambda: self._banner.setVisible(False))

    # ── Chat Actions ──

    def _refresh_chat(self):
        if not self._current_chat_id:
            return
        dialog = ConfirmDialog("Refresh Conversation?", "This will reload the current conversation.", self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self._refresh_btn.setEnabled(False)
            self._refresh_btn.setText("⏳")
            QTimer.singleShot(100, self._do_refresh)

    def _do_refresh(self):
        if self._current_chat_id:
            self._load_messages()
        self._refresh_btn.setText("🔄")
        self._refresh_btn.setEnabled(True)
        self._show_success("Chat refreshed successfully")

    def _new_chat(self):
        dialog = ConfirmDialog("Start a new conversation?", "Clear current chat and start fresh.", self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self._current_chat_id = None
            self._clear_chat()
            self._title_label.setText("Miti Chat")
            self._create_welcome(self.theme.get_colors())
            self._show_success("New conversation started")
            self.new_chat_requested.emit()

    def _clear_conversation(self):
        if not self._current_chat_id:
            return
        dialog = ConfirmDialog("Clear all messages?", "This will permanently delete all messages in this conversation.", self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.auth.delete_chat_messages(self._current_chat_id)
            self._messages = []
            self._clear_chat()
            self._create_welcome(self.theme.get_colors())
            self._show_success("Chat cleared successfully")

    def _export_chat(self):
        if not self._current_chat_id:
            self._show_banner("No chat to export. Start a conversation first.")
            return
        try:
            from services.export_service import ExportService
            export_service = ExportService()
            path = export_service.export_chat(self._current_chat_id, "markdown")
            if path:
                self._show_success(f"Chat exported to: {path}")
            else:
                self._show_banner("Export failed. Check the logs.")
        except Exception as e:
            self._show_banner(f"Export error: {e}")

    def _download_history(self):
        if not self._current_chat_id:
            self._show_banner("No chat history to download.")
            return
        try:
            from services.export_service import ExportService
            export_service = ExportService()
            path = export_service.export_chat(self._current_chat_id, "markdown")
            if path:
                self._show_success(f"History saved to: {path}")
            else:
                self._show_banner("Download failed.")
        except Exception as e:
            self._show_banner(f"Download error: {e}")

    def _edit_message(self, text: str):
        self._input.setText(text)

    def _delete_message(self):
        if self._messages:
            last = self._messages.pop()
            if last["role"] == "user" and self._current_chat_id:
                try:
                    self.auth.delete_message(last["id"])
                except Exception:
                    pass
            self._clear_chat()
            for msg in self._messages:
                self._add_bubble(msg["content"], msg["role"], msg.get("created_at", ""))
            self._show_success("Message deleted")

    # ── Utility ──

    def _auto_resize(self):
        doc = self._input.document()
        h = int(doc.size().height())
        self._input.setFixedHeight(min(max(h + 22, 48), 150))

    def _copy_text(self, text: str):
        from PyQt6.QtWidgets import QApplication
        QApplication.clipboard().setText(text)

    def _on_model_changed(self, idx: int):
        model = self._model_combo.itemData(idx)
        if model and self._current_chat_id:
            self.auth.update_chat(self._current_chat_id, model=model)

    def _attach_file(self):
        files, _ = QFileDialog.getOpenFileNames(self, "Attach Files", "", "All Files (*)")
        if not files:
            return
        for fp in files:
            user = self.auth.current_user
            if not user:
                continue
            ok, result = self.file_service.handle_file(fp, user["id"], self._current_chat_id)
            if ok and result.get("content_text"):
                self._input.append(f"\n--- {result['filename']} ---\n{result['content_text']}\n--- End ---\n")

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent):
        for url in event.mimeData().urls():
            fp = url.toLocalFile()
            if fp:
                user = self.auth.current_user
                if user:
                    ok, result = self.file_service.handle_file(fp, user["id"], self._current_chat_id)
                    if ok and result.get("content_text"):
                        self._input.append(f"\n--- {result['filename']} ---\n{result['content_text']}\n--- End ---\n")

    def eventFilter(self, obj, event):
        if obj == self._input and event.type() == event.Type.KeyPress:
            if event.key() == Qt.Key.Key_Return and not event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
                self._send()
                return True
        return super().eventFilter(obj, event)
