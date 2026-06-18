from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTextEdit, QPushButton,
    QScrollArea, QLabel, QFrame, QFileDialog, QComboBox, QSizePolicy,
    QGraphicsOpacityEffect,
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


class ChatWidget(QFrame):
    chat_title_changed = pyqtSignal(str)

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

        self.conn.status_changed.connect(self._on_conn_status)
        self.conn.models_updated.connect(self._on_models_updated)
        self.theme.theme_changed.connect(self._on_theme_changed)

        self._setup_ui()
        QTimer.singleShot(2000, self._check_ollama)

    def _on_theme_changed(self):
        colors = self.theme.get_colors()
        self.setStyleSheet(f"background: {colors['bg_primary']};")
        self._scroll.setStyleSheet(
            f"QScrollArea {{ background: {colors['bg_primary']}; border: none; }}"
        )
        self._scroll_content.setStyleSheet(f"background: {colors['bg_primary']};")
        self._header.setStyleSheet(
            f"background: {colors['bg_primary']}; border-bottom: 1px solid {colors['border']};"
        )
        self._title_label.setStyleSheet(
            f"font-size: 16px; font-weight: 600; color: {colors['text_primary']}; background: transparent;"
        )

        accent = colors['accent']
        self._send_btn.setStyleSheet(f"""
            QPushButton {{
                background: {accent}; border: none; border-radius: 22px;
                font-size: 20px; color: #ffffff;
            }}
            QPushButton:hover {{ background: {colors['accent_hover']}; }}
            QPushButton:pressed {{ background: {colors['accent']}; }}
            QPushButton:disabled {{ background: {colors['bg_surface']}; color: {colors['text_muted']}; }}
        """)
        self._file_btn.setStyleSheet(f"""
            QPushButton {{
                background: {colors['input_bg']}; border: 1.5px solid {colors['border']};
                border-radius: 22px; font-size: 18px; color: {colors['text_muted']};
            }}
            QPushButton:hover {{ background: {colors['hover']}; border-color: {accent}; }}
        """)
        self._input.setStyleSheet(f"""
            QTextEdit {{
                background: {colors['input_bg']}; border: 1.5px solid {colors['border']};
                border-radius: 22px; padding: 10px 18px;
                font-size: 14px; color: {colors['text_primary']};
                selection-background-color: {accent};
            }}
            QTextEdit:focus {{ border: 1.5px solid {accent}; }}
        """)
        self._input_container.setStyleSheet(f"""
            QFrame {{
                background: {colors['bg_primary']};
            }}
        """)
        self._stop_btn.setStyleSheet(f"""
            QPushButton {{
                background: {colors['error']}; border: none; border-radius: 8px;
                padding: 6px 18px; font-size: 12px; font-weight: 600; color: #ffffff;
            }}
            QPushButton:hover {{ background: #dc2626; }}
        """)

    def _setup_ui(self):
        colors = self.theme.get_colors()
        self.setAcceptDrops(True)
        self.setStyleSheet(f"background: {colors['bg_primary']};")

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
            f"QPushButton {{ background: rgba(255,255,255,0.2); border: 1px solid rgba(255,255,255,0.4); "
            f"border-radius: 14px; font-size: 11px; font-weight: 600; color: white; }}"
            f"QPushButton:hover {{ background: rgba(255,255,255,0.35); }}"
            f"QPushButton:pressed {{ background: rgba(255,255,255,0.15); }}"
        )
        self._retry_btn.clicked.connect(self._retry_connection)
        b_layout.addWidget(self._retry_btn)
        layout.addWidget(self._banner)

        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self._scroll.setStyleSheet(
            f"QScrollArea {{ background: {colors['bg_primary']}; border: none; }}"
        )

        self._scroll_content = QWidget()
        self._scroll_content.setStyleSheet(f"background: {colors['bg_primary']};")
        self._chat_layout = QVBoxLayout(self._scroll_content)
        self._chat_layout.setContentsMargins(0, 0, 0, 16)
        self._chat_layout.setSpacing(0)
        self._chat_layout.addStretch()

        self._scroll.setWidget(self._scroll_content)
        layout.addWidget(self._scroll, 1)

        self._create_welcome(colors)
        self._build_input(colors, layout)

    def _build_header(self, colors):
        header = QFrame()
        header.setFixedHeight(52)
        header.setStyleSheet(
            f"background: {colors['bg_primary']}; border-bottom: 1px solid {colors['border']};"
        )
        hl = QHBoxLayout(header)
        hl.setContentsMargins(24, 6, 24, 6)

        self._title_label = QLabel("New chat")
        self._title_label.setStyleSheet(
            f"font-size: 16px; font-weight: 600; color: {colors['text_primary']}; background: transparent;"
        )
        hl.addWidget(self._title_label)
        hl.addStretch()

        self._status_dot = QLabel()
        self._status_dot.setFixedSize(8, 8)
        self._status_dot.setStyleSheet(f"background: {colors['text_muted']}; border-radius: 4px;")
        self._status_dot.setToolTip("Checking Ollama...")
        hl.addWidget(self._status_dot)
        hl.addSpacing(8)

        self._model_combo = QComboBox()
        self._model_combo.setMinimumWidth(140)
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
        return header

    def _build_input(self, colors, layout):
        self._input_container = QFrame()
        self._input_container.setStyleSheet(
            f"background: {colors['bg_primary']};"
        )
        inner = QVBoxLayout(self._input_container)
        inner.setContentsMargins(0, 0, 0, 0)
        inner.setSpacing(0)

        row = QHBoxLayout()
        row.setContentsMargins(20, 10, 20, 12)
        row.setSpacing(8)

        row.addStretch()
        input_wrapper = QHBoxLayout()
        input_wrapper.setSpacing(8)
        input_wrapper.setContentsMargins(0, 0, 0, 0)

        self._file_btn = QPushButton("📎")
        self._file_btn.setFixedSize(44, 44)
        self._file_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._file_btn.setToolTip("Attach file")
        self._file_btn.setStyleSheet(f"""
            QPushButton {{
                background: {colors['input_bg']}; border: 1.5px solid {colors['border']};
                border-radius: 22px; font-size: 18px; color: {colors['text_muted']};
            }}
            QPushButton:hover {{ background: {colors['hover']}; border-color: {colors['accent']}; }}
        """)
        self._file_btn.clicked.connect(self._attach_file)
        input_wrapper.addWidget(self._file_btn)

        self._input = QTextEdit()
        self._input.setPlaceholderText("Message Miti_Chat...")
        self._input.setFixedHeight(44)
        self._input.setMinimumHeight(44)
        self._input.setMaximumHeight(120)
        self._input.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self._input.setStyleSheet(f"""
            QTextEdit {{
                background: {colors['input_bg']}; border: 1.5px solid {colors['border']};
                border-radius: 22px; padding: 10px 18px;
                font-size: 14px; color: {colors['text_primary']};
                selection-background-color: {colors['accent']};
            }}
            QTextEdit:focus {{ border: 1.5px solid {colors['accent']}; }}
        """)
        self._input.textChanged.connect(self._auto_resize)
        self._input.installEventFilter(self)
        input_wrapper.addWidget(self._input, 1)

        self._send_btn = QPushButton("➤")
        self._send_btn.setFixedSize(44, 44)
        self._send_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._send_btn.setToolTip("Send (Enter)")
        self._send_btn.setStyleSheet(f"""
            QPushButton {{
                background: {colors['accent']}; border: none; border-radius: 22px;
                font-size: 20px; color: #ffffff;
            }}
            QPushButton:hover {{ background: {colors['accent_hover']}; }}
            QPushButton:pressed {{ background: {colors['accent']}; }}
            QPushButton:disabled {{ background: {colors['bg_surface']}; color: {colors['text_muted']}; }}
        """)
        self._send_btn.clicked.connect(self._send)
        input_wrapper.addWidget(self._send_btn)

        row.addLayout(input_wrapper)
        row.addStretch()
        inner.addLayout(row)

        stop_row = QHBoxLayout()
        self._stop_btn = QPushButton("■  Stop generating")
        self._stop_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._stop_btn.setStyleSheet(f"""
            QPushButton {{
                background: {colors['error']}; border: none; border-radius: 8px;
                padding: 6px 18px; font-size: 12px; font-weight: 600; color: #ffffff;
            }}
            QPushButton:hover {{ background: #dc2626; }}
        """)
        self._stop_btn.setVisible(False)
        self._stop_btn.clicked.connect(self._stop)
        stop_row.addStretch()
        stop_row.addWidget(self._stop_btn)
        stop_row.addStretch()
        inner.addLayout(stop_row)

        hint = QLabel("Miti_Chat may produce inaccurate information. Verify important facts.")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hint.setStyleSheet(f"font-size: 11px; color: {colors['text_muted']}; background: transparent; padding: 0 20px 14px 20px;")
        inner.addWidget(hint)

        layout.addWidget(self._input_container)

    def _create_welcome(self, colors):
        w = QFrame()
        w.setStyleSheet("background: transparent;")
        wl = QVBoxLayout(w)
        wl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        wl.setContentsMargins(40, 40, 40, 40)
        wl.setSpacing(16)

        icon = QLabel("✦")
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon.setStyleSheet(f"font-size: 36px; color: {colors['accent']}; background: transparent;")
        wl.addWidget(icon)

        title = QLabel("How can I help you today?")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet(
            f"font-size: 26px; font-weight: 700; color: {colors['text_primary']}; background: transparent; letter-spacing: -0.5px;"
        )
        wl.addWidget(title)

        desc = QLabel("Ask me anything — code, debug, explain, or create")
        desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        desc.setStyleSheet(f"font-size: 14px; color: {colors['text_secondary']}; background: transparent;")
        wl.addWidget(desc)
        wl.addSpacing(8)

        grid = QHBoxLayout()
        grid.setAlignment(Qt.AlignmentFlag.AlignCenter)
        grid.setSpacing(8)
        prompts = [
            ("💻  Write code", "Write Python code"),
            ("🐛  Debug", "Debug an issue"),
            ("📝  Explain", "Explain a concept"),
            ("⚡  Optimize", "Optimize my code"),
        ]
        for display, action_text in prompts:
            btn = QPushButton(display)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setStyleSheet(f"""
                QPushButton {{
                    background: {colors['bg_surface']}; border: 1px solid {colors['border']};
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
        self._status_dot.setStyleSheet(f"background: {colors['success']}; border-radius: 4px;")
        self._status_dot.setToolTip("Connected to Ollama")
        self._banner.setVisible(False)
        self._retry_btn.setEnabled(True)

    def _set_offline(self, detail: str = "disconnected"):
        colors = self.theme.get_colors()
        self._status_dot.setStyleSheet(f"background: {colors['error']}; border-radius: 4px;")
        self._status_dot.setToolTip("Ollama is offline")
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

        if self.conn.status != "connected":
            self._show_banner("Ollama is not running. Start it with `ollama serve` to use AI features.")
            return

        user = self.auth.current_user
        if not user:
            return

        self._is_generating = True
        self._send_btn.setEnabled(False)
        self._stop_btn.setVisible(True)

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

        messages = self.context_engine.build_messages(
            text, self._messages,
            user_id=user["id"],
            memories=self.memory_manager.get_relevant_memories(user["id"], text),
        )

        self._gen = GenerateThread(self.ollama, model, messages)
        self._gen.token.connect(self._on_token)
        self._gen.done.connect(self._on_done)
        self._gen.fail.connect(self._on_fail)
        self._gen.start()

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
        self._stop_btn.setVisible(False)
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
        self._stop_btn.setVisible(False)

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

    # ── Utility ──

    def _auto_resize(self):
        doc = self._input.document()
        h = int(doc.size().height())
        self._input.setFixedHeight(min(max(h + 20, 44), 120))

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
