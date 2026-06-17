from PyQt6.QtWidgets import (
    QFrame, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QSizePolicy,
    QGraphicsOpacityEffect,
)
from PyQt6.QtCore import Qt, pyqtSignal, QPropertyAnimation, QEasingCurve
from PyQt6.QtGui import QPainter, QColor, QBrush, QFont
from ui.theme_manager import ThemeManager
from ui.components.markdown_renderer import MarkdownRenderer
import datetime


class AvatarCircle(QLabel):
    def __init__(self, role: str, parent=None):
        super().__init__(parent)
        self.role = role
        self.setFixedSize(28, 28)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        colors = ThemeManager.get_instance().get_colors()
        if self.role == "user":
            painter.setBrush(QBrush(QColor(colors['accent'])))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(self.rect(), 6, 6)
            painter.setPen(QColor('#ffffff'))
            painter.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "U")
        else:
            bg = QColor(colors['accent'])
            bg.setAlpha(30)
            painter.setBrush(QBrush(bg))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(self.rect(), 6, 6)
            painter.setPen(QColor(colors['accent']))
            painter.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "M")


class _UserBubble(QFrame):
    def __init__(self, text: str, parent=None):
        super().__init__(parent)
        colors = ThemeManager.get_instance().get_colors()
        self.setMaximumWidth(520)
        self.setStyleSheet(f"""
            _UserBubble {{
                background: {colors['user_bubble']};
                border-radius: 18px 18px 4px 18px;
                padding: 10px 16px;
            }}
        """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        label = QLabel(text)
        label.setWordWrap(True)
        label.setStyleSheet(f"color: {colors['user_text']}; font-size: 14px; background: transparent; line-height: 1.4;")
        layout.addWidget(label)


class ChatBubble(QFrame):
    copy_requested = pyqtSignal(str)
    regenerate_requested = pyqtSignal()

    def __init__(self, content: str, role: str, timestamp: str = "", parent=None):
        super().__init__(parent)
        self.content = content
        self.role = role
        self.timestamp = timestamp
        self.theme = ThemeManager.get_instance()
        self._renderer = None
        self._copy_btn = None
        self._regenerate_btn = None
        self._setup_ui()
        self._animate_enter()

    def _setup_ui(self):
        colors = self.theme.get_colors()
        is_user = self.role == "user"

        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        self.setStyleSheet("background: transparent;")

        main = QHBoxLayout(self)
        main.setContentsMargins(20 if not is_user else 0, 4, 20 if is_user else 0, 4)
        main.setSpacing(12)

        if is_user:
            main.addStretch()
            bubble = _UserBubble(self.content)
            main.addWidget(bubble)
        else:
            avatar = AvatarCircle(self.role)
            main.addWidget(avatar, alignment=Qt.AlignmentFlag.AlignTop)

            body = QVBoxLayout()
            body.setSpacing(4)
            body.setContentsMargins(0, 0, 0, 0)

            header = QHBoxLayout()
            header.setSpacing(8)

            name_label = QLabel("Miti_Chat AI")
            name_label.setStyleSheet(
                f"font-weight: 600; font-size: 13px; color: {colors['text_primary']}; background: transparent;"
            )
            header.addWidget(name_label)

            if self.timestamp:
                ts_label = QLabel(self._format_timestamp(self.timestamp))
                ts_label.setStyleSheet(
                    f"font-size: 11px; color: {colors['text_muted']}; background: transparent;"
                )
                header.addWidget(ts_label)

            header.addStretch()
            body.addLayout(header)

            self._renderer = MarkdownRenderer()
            self._renderer.set_content(self.content)
            body.addWidget(self._renderer)

            actions = QHBoxLayout()
            actions.setSpacing(6)
            actions.setContentsMargins(0, 8, 0, 0)

            self._copy_btn = self._action_btn("Copy")
            self._copy_btn.clicked.connect(lambda: self.copy_requested.emit(self.content))
            actions.addWidget(self._copy_btn)

            self._regenerate_btn = self._action_btn("Regenerate")
            self._regenerate_btn.clicked.connect(self.regenerate_requested.emit)
            actions.addWidget(self._regenerate_btn)

            actions.addStretch()
            body.addLayout(actions)

            main.addLayout(body)
            main.addStretch()

    def update_content(self, text: str):
        self.content = text
        if self._renderer:
            self._renderer.set_content(text)

    def _action_btn(self, text: str) -> QPushButton:
        colors = self.theme.get_colors()
        btn = QPushButton(text)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent; border: 1px solid {colors['border']};
                border-radius: 6px; font-size: 11px; padding: 4px 10px;
                color: {colors['text_muted']};
            }}
            QPushButton:hover {{
                background: {colors['hover']};
                border-color: {colors['accent']};
                color: {colors['text_primary']};
            }}
        """)
        return btn

    def _animate_enter(self):
        opacity_effect = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(opacity_effect)

        anim = QPropertyAnimation(opacity_effect, b"opacity")
        anim.setDuration(300)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        anim.start()

    def _format_timestamp(self, ts: str) -> str:
        try:
            dt = datetime.datetime.fromisoformat(ts)
            now = datetime.datetime.now()
            if dt.date() == now.date():
                return dt.strftime("%I:%M %p")
            return dt.strftime("%b %d, %I:%M %p")
        except Exception:
            return ""
