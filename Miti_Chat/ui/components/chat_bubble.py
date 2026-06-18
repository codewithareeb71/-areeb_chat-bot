from PyQt6.QtWidgets import (
    QFrame, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QSizePolicy,
    QGraphicsOpacityEffect, QWidget,
)
from PyQt6.QtCore import Qt, pyqtSignal, QPropertyAnimation, QEasingCurve
from PyQt6.QtGui import QPainter, QColor, QBrush, QFont
from ui.theme_manager import ThemeManager
from ui.components.markdown_renderer import MarkdownRenderer
import datetime


class AvatarCircle(QWidget):
    def __init__(self, role: str, parent=None):
        super().__init__(parent)
        self.role = role
        self.setFixedSize(32, 32)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        colors = ThemeManager.get_instance().get_colors()
        if self.role == "user":
            painter.setBrush(QBrush(QColor(colors['accent'])))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(self.rect(), 8, 8)
            painter.setPen(QColor('#ffffff'))
            painter.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "U")
        else:
            painter.setBrush(QBrush(QColor(colors['accent'])))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(self.rect(), 8, 8)
            painter.setPen(QColor('#ffffff'))
            painter.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "M")


class UserBubble(QFrame):
    edit_requested = pyqtSignal(str)
    delete_requested = pyqtSignal()

    def __init__(self, text: str, timestamp: str = "", parent=None):
        super().__init__(parent)
        self.text = text
        self.timestamp = timestamp
        self.theme = ThemeManager.get_instance()
        self._setup_ui()
        self._animate_enter()

    def _setup_ui(self):
        colors = self.theme.get_colors()

        self.setMaximumWidth(int(self.parent().width() * 0.7) if self.parent() else 520)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        outer.addStretch()

        col = QVBoxLayout()
        col.setSpacing(4)
        col.setContentsMargins(0, 0, 0, 0)

        meta = QHBoxLayout()
        meta.setSpacing(0)
        meta.addStretch()
        ts = QLabel(self._fmt_ts(self.timestamp))
        ts.setStyleSheet("font-size: 11px; color: #94A3B8; background: transparent;")
        meta.addWidget(ts)
        col.addLayout(meta)

        row = QHBoxLayout()
        row.setSpacing(10)
        row.setContentsMargins(0, 0, 4, 0)

        bubble = QFrame()
        bubble.setStyleSheet(f"""
            QFrame {{
                background: {colors['user_bubble']};
                border-radius: 18px 18px 4px 18px;
            }}
        """)
        bl = QVBoxLayout(bubble)
        bl.setContentsMargins(16, 10, 16, 10)
        label = QLabel(self.text)
        label.setWordWrap(True)
        label.setStyleSheet(
            f"color: {colors['user_text']}; font-size: 15px; background: transparent; line-height: 1.6;"
        )
        bl.addWidget(label)

        row.addStretch()
        row.addWidget(bubble)
        row.addWidget(AvatarCircle("user"), alignment=Qt.AlignmentFlag.AlignBottom)
        col.addLayout(row)

        acts = QHBoxLayout()
        acts.setSpacing(8)
        acts.setContentsMargins(0, 2, 10, 0)
        acts.addStretch()
        edit_btn = self._action_btn("Edit")
        edit_btn.clicked.connect(lambda: self.edit_requested.emit(self.text))
        acts.addWidget(edit_btn)
        delete_btn = self._action_btn("Delete")
        delete_btn.clicked.connect(self.delete_requested.emit)
        acts.addWidget(delete_btn)
        col.addLayout(acts)

        outer.addLayout(col)

    def _action_btn(self, text: str) -> QPushButton:
        colors = self.theme.get_colors()
        btn = QPushButton(text)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setFixedHeight(26)
        btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent; border: none;
                border-radius: 6px; font-size: 11px; padding: 2px 8px;
                color: {colors['text_muted']};
            }}
            QPushButton:hover {{
                background: {colors['hover']}; color: {colors['text_primary']};
            }}
        """)
        return btn

    def _animate_enter(self):
        eff = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(eff)
        anim = QPropertyAnimation(eff, b"opacity")
        anim.setDuration(250)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        anim.start()

    def _fmt_ts(self, ts: str) -> str:
        if not ts:
            return ""
        try:
            dt = datetime.datetime.fromisoformat(ts)
            now = datetime.datetime.now()
            if dt.date() == now.date():
                return dt.strftime("%I:%M %p")
            return dt.strftime("%b %d, %I:%M %p")
        except Exception:
            return ""


class AIBubble(QFrame):
    copy_requested = pyqtSignal(str)
    regenerate_requested = pyqtSignal()
    like_requested = pyqtSignal()
    dislike_requested = pyqtSignal()

    def __init__(self, content: str, timestamp: str = "", parent=None):
        super().__init__(parent)
        self.content = content
        self.timestamp = timestamp
        self.theme = ThemeManager.get_instance()
        self._renderer = None
        self._setup_ui()
        self._animate_enter()

    def _setup_ui(self):
        colors = self.theme.get_colors()
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        self.setStyleSheet("background: transparent;")

        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(12)

        outer.addWidget(AvatarCircle("assistant"), alignment=Qt.AlignmentFlag.AlignTop)

        body = QVBoxLayout()
        body.setSpacing(4)
        body.setContentsMargins(0, 0, 0, 0)

        header = QHBoxLayout()
        header.setSpacing(8)
        name = QLabel("Miti Chat")
        name.setStyleSheet(
            f"font-weight: 700; font-size: 14px; color: {colors['text_primary']}; background: transparent;"
        )
        header.addWidget(name)
        ts = QLabel(self._fmt_ts(self.timestamp))
        ts.setStyleSheet("font-size: 11px; color: #94A3B8; background: transparent;")
        header.addWidget(ts)
        header.addStretch()
        body.addLayout(header)

        self._renderer = MarkdownRenderer()
        self._renderer.set_content(self.content)
        body.addWidget(self._renderer)

        acts = QHBoxLayout()
        acts.setSpacing(4)
        acts.setContentsMargins(0, 8, 0, 0)

        copy_btn = self._icon_btn("📋", "Copy")
        copy_btn.clicked.connect(lambda: self.copy_requested.emit(self.content))
        acts.addWidget(copy_btn)

        regen_btn = self._icon_btn("🔄", "Regenerate")
        regen_btn.clicked.connect(self.regenerate_requested.emit)
        acts.addWidget(regen_btn)

        like_btn = self._icon_btn("👍", "Like")
        like_btn.clicked.connect(self.like_requested.emit)
        acts.addWidget(like_btn)

        dislike_btn = self._icon_btn("👎", "Dislike")
        dislike_btn.clicked.connect(self.dislike_requested.emit)
        acts.addWidget(dislike_btn)

        acts.addStretch()
        body.addLayout(acts)

        outer.addLayout(body)
        outer.addStretch()

    def update_content(self, text: str):
        self.content = text
        if self._renderer:
            self._renderer.set_content(text)

    def _icon_btn(self, icon: str, tip: str) -> QPushButton:
        colors = self.theme.get_colors()
        btn = QPushButton(icon)
        btn.setToolTip(tip)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setFixedSize(30, 28)
        btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent; border: 1px solid transparent;
                border-radius: 6px; font-size: 13px; padding: 0;
            }}
            QPushButton:hover {{
                background: {colors['hover']};
            }}
        """)
        return btn

    def _animate_enter(self):
        eff = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(eff)
        anim = QPropertyAnimation(eff, b"opacity")
        anim.setDuration(250)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        anim.start()

    def _fmt_ts(self, ts: str) -> str:
        if not ts:
            return ""
        try:
            dt = datetime.datetime.fromisoformat(ts)
            now = datetime.datetime.now()
            if dt.date() == now.date():
                return dt.strftime("%I:%M %p")
            return dt.strftime("%b %d, %I:%M %p")
        except Exception:
            return ""


class ChatBubble(QFrame):
    copy_requested = pyqtSignal(str)
    regenerate_requested = pyqtSignal()
    edit_requested = pyqtSignal(str)
    delete_requested = pyqtSignal()
    like_requested = pyqtSignal()
    dislike_requested = pyqtSignal()

    def __init__(self, content: str, role: str, timestamp: str = "", parent=None):
        super().__init__(parent)
        self.content = content
        self.role = role
        self.timestamp = timestamp
        self.theme = ThemeManager.get_instance()

        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        self.setStyleSheet("background: transparent;")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        if role == "user":
            self._inner = UserBubble(content, timestamp)
            self._inner.edit_requested.connect(self.edit_requested.emit)
            self._inner.delete_requested.connect(self.delete_requested.emit)
        else:
            self._inner = AIBubble(content, timestamp)
            self._inner.copy_requested.connect(self.copy_requested.emit)
            self._inner.regenerate_requested.connect(self.regenerate_requested.emit)
            self._inner.like_requested.connect(self.like_requested.emit)
            self._inner.dislike_requested.connect(self.dislike_requested.emit)

        layout.addWidget(self._inner)

        self._animate_enter()

    def update_content(self, text: str):
        self.content = text
        if self.role == "assistant" and isinstance(self._inner, AIBubble):
            self._inner.update_content(text)

    def _animate_enter(self):
        eff = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(eff)
        anim = QPropertyAnimation(eff, b"opacity")
        anim.setDuration(250)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        anim.start()
