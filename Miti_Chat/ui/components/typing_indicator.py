from PyQt6.QtWidgets import QWidget, QHBoxLayout, QFrame, QLabel
from PyQt6.QtCore import Qt, QPropertyAnimation, QEasingCurve, QTimer, pyqtProperty
from PyQt6.QtGui import QPainter, QColor, QBrush
from ui.theme_manager import ThemeManager


class BouncingDot(QWidget):
    def __init__(self, color: QColor, delay: int, parent=None):
        super().__init__(parent)
        self._dot_color = color
        self._scale_val = 1.0
        self.setFixedSize(8, 8)

        self._anim = QPropertyAnimation(self, b"scale")
        self._anim.setDuration(600)
        self._anim.setStartValue(1.0)
        self._anim.setKeyValueAt(0.3, 0.35)
        self._anim.setKeyValueAt(0.6, 0.35)
        self._anim.setEndValue(1.0)
        self._anim.setEasingCurve(QEasingCurve.Type.InOutSine)
        self._anim.setLoopCount(-1)

        QTimer.singleShot(delay, self._anim.start)

    def get_scale(self) -> float:
        return self._scale_val

    def set_scale(self, val: float):
        self._scale_val = val
        self.update()

    scale = pyqtProperty(float, get_scale, set_scale)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setBrush(QBrush(self._dot_color))
        painter.setPen(Qt.PenStyle.NoPen)
        cx = self.width() / 2
        cy = self.height() / 2
        r = (self.width() / 2) * self._scale_val
        painter.drawEllipse(int(cx - r), int(cy - r), int(r * 2), int(r * 2))


class TypingIndicator(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.theme = ThemeManager.get_instance()
        self._setup_ui()

    def _setup_ui(self):
        colors = self.theme.get_colors()

        self.setFixedHeight(52)
        self.setStyleSheet("TypingIndicator { background: transparent; border: none; }")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(20, 0, 20, 0)
        layout.setSpacing(8)

        dot_color = QColor(colors["text_muted"])
        for i in range(3):
            dot = BouncingDot(dot_color, i * 160)
            layout.addWidget(dot)

        label = QLabel("Miti_Chat is thinking...")
        label.setStyleSheet(f"font-size: 12px; color: {colors['text_muted']}; background: transparent;")
        layout.addWidget(label)

        layout.addStretch()
