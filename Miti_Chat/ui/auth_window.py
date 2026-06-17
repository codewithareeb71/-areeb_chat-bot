from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QStackedWidget, QWidget, QFrame, QGraphicsOpacityEffect,
)
from PyQt6.QtCore import Qt, pyqtSignal, QPropertyAnimation, QEasingCurve, QTimer
from PyQt6.QtGui import QFont
from ui.theme_manager import ThemeManager
from auth.auth_manager import AuthManager


class AnimatedStack(QStackedWidget):
    def slide_to(self, index: int):
        if index == self.currentIndex():
            return
        self.setCurrentIndex(index)


class AuthWindow(QDialog):
    login_successful = pyqtSignal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.theme = ThemeManager.get_instance()
        self.auth = AuthManager()
        self._setup_ui()

    def _setup_ui(self):
        c = self.theme.get_colors()
        self.setWindowTitle("Miti_Chat AI")
        self.setFixedSize(420, 620)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setStyleSheet(f"""
            QDialog {{
                background: transparent;
            }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        card = QFrame()
        card.setObjectName("authCard")
        card.setStyleSheet(f"""
            #authCard {{
                background: {c['bg_primary']};
                border-radius: 24px;
                border: 1px solid {c['border']};
            }}
        """)

        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(0, 0, 0, 0)
        card_layout.setSpacing(0)

        title_bar = QHBoxLayout()
        title_bar.setContentsMargins(28, 20, 20, 0)
        title = QLabel("Miti_Chat")
        title.setStyleSheet(
            f"font-size: 16px; font-weight: 700; color: {c['text_primary']}; background: transparent; letter-spacing: -0.3px;"
        )
        title_bar.addWidget(title)
        title_bar.addStretch()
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
        close_btn.clicked.connect(self.reject)
        title_bar.addWidget(close_btn)
        card_layout.addLayout(title_bar)

        self.stacked = AnimatedStack()
        self.stacked.addWidget(self._create_login_page())
        self.stacked.addWidget(self._create_register_page())
        self.stacked.addWidget(self._create_forgot_page())
        self.stacked.setStyleSheet("background: transparent;")
        card_layout.addWidget(self.stacked, 1)

        layout.addSpacing(40)
        layout.addWidget(card, alignment=Qt.AlignmentFlag.AlignCenter)

    # ── Login Page ──

    def _create_login_page(self) -> QWidget:
        c = self.theme.get_colors()
        page = QWidget()
        page.setStyleSheet("background: transparent;")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(40, 16, 40, 36)
        layout.setSpacing(0)

        icon = QLabel("✦")
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon.setStyleSheet(f"font-size: 28px; color: {c['accent']}; background: transparent;")
        layout.addWidget(icon)
        layout.addSpacing(8)

        welcome = QLabel("Welcome back")
        welcome.setAlignment(Qt.AlignmentFlag.AlignCenter)
        welcome.setStyleSheet(
            f"font-size: 24px; font-weight: 700; color: {c['text_primary']}; background: transparent; letter-spacing: -0.5px;"
        )
        layout.addWidget(welcome)
        layout.addSpacing(4)

        subtitle = QLabel("Sign in to continue with Miti_Chat")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setStyleSheet(
            f"font-size: 13px; color: {c['text_secondary']}; background: transparent;"
        )
        layout.addWidget(subtitle)
        layout.addSpacing(28)

        self.login_error = QLabel("")
        self.login_error.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.login_error.setWordWrap(True)
        self.login_error.setStyleSheet(
            f"font-size: 12px; color: {c['error']}; background: transparent; padding: 6px 12px;"
        )
        self.login_error.setVisible(False)
        layout.addWidget(self.login_error)
        layout.addSpacing(4)

        self.login_email = QLineEdit()
        self.login_email.setPlaceholderText("Email or username")
        self.login_email.setStyleSheet(self._input_style(c))
        self.login_email.returnPressed.connect(self._handle_login)
        layout.addWidget(self.login_email)
        layout.addSpacing(14)

        self.login_password = QLineEdit()
        self.login_password.setPlaceholderText("Password")
        self.login_password.setEchoMode(QLineEdit.EchoMode.Password)
        self.login_password.setStyleSheet(self._input_style(c))
        self.login_password.returnPressed.connect(self._handle_login)
        layout.addWidget(self.login_password)
        layout.addSpacing(6)

        forgot_btn = QPushButton("Forgot password?")
        forgot_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        forgot_btn.setStyleSheet(self._link_style(c))
        forgot_btn.clicked.connect(lambda: self.stacked.slide_to(2))
        layout.addWidget(forgot_btn, alignment=Qt.AlignmentFlag.AlignRight)
        layout.addSpacing(20)

        login_btn = QPushButton("Sign in")
        login_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        login_btn.setStyleSheet(self._primary_btn_style(c))
        login_btn.clicked.connect(self._handle_login)
        layout.addWidget(login_btn)
        layout.addSpacing(20)

        footer = QHBoxLayout()
        footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        no_account = QLabel("Don't have an account?")
        no_account.setStyleSheet(f"color: {c['text_muted']}; font-size: 13px; background: transparent;")
        footer.addWidget(no_account)
        register_link = QPushButton("Sign up")
        register_link.setCursor(Qt.CursorShape.PointingHandCursor)
        register_link.setStyleSheet(self._inline_link_style(c))
        register_link.clicked.connect(lambda: self.stacked.slide_to(1))
        footer.addWidget(register_link)
        layout.addLayout(footer)

        layout.addStretch()
        return page

    # ── Register Page ──

    def _create_register_page(self) -> QWidget:
        c = self.theme.get_colors()
        page = QWidget()
        page.setStyleSheet("background: transparent;")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(40, 24, 40, 36)
        layout.setSpacing(0)

        back_btn = QPushButton("←  Back")
        back_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        back_btn.setStyleSheet(self._link_style(c))
        back_btn.clicked.connect(lambda: self.stacked.slide_to(0))
        layout.addWidget(back_btn)
        layout.addSpacing(12)

        welcome = QLabel("Create account")
        welcome.setStyleSheet(f"font-size: 24px; font-weight: 700; color: {c['text_primary']}; background: transparent; letter-spacing: -0.5px;")
        layout.addWidget(welcome)
        layout.addSpacing(4)

        subtitle = QLabel("Start your journey with Miti_Chat")
        subtitle.setStyleSheet(f"font-size: 13px; color: {c['text_secondary']}; background: transparent;")
        layout.addWidget(subtitle)
        layout.addSpacing(24)

        self.register_error = QLabel("")
        self.register_error.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.register_error.setWordWrap(True)
        self.register_error.setStyleSheet(f"font-size: 12px; color: {c['error']}; background: transparent; padding: 6px 12px;")
        self.register_error.setVisible(False)
        layout.addWidget(self.register_error)
        layout.addSpacing(4)

        self.register_username = QLineEdit()
        self.register_username.setPlaceholderText("Username")
        self.register_username.setStyleSheet(self._input_style(c))
        layout.addWidget(self.register_username)
        layout.addSpacing(12)

        self.register_email = QLineEdit()
        self.register_email.setPlaceholderText("Email address")
        self.register_email.setStyleSheet(self._input_style(c))
        layout.addWidget(self.register_email)
        layout.addSpacing(12)

        self.register_password = QLineEdit()
        self.register_password.setPlaceholderText("Password (8+ characters)")
        self.register_password.setEchoMode(QLineEdit.EchoMode.Password)
        self.register_password.setStyleSheet(self._input_style(c))
        layout.addWidget(self.register_password)
        layout.addSpacing(12)

        self.register_confirm = QLineEdit()
        self.register_confirm.setPlaceholderText("Confirm password")
        self.register_confirm.setEchoMode(QLineEdit.EchoMode.Password)
        self.register_confirm.setStyleSheet(self._input_style(c))
        self.register_confirm.returnPressed.connect(self._handle_register)
        layout.addWidget(self.register_confirm)
        layout.addSpacing(24)

        register_btn = QPushButton("Create account")
        register_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        register_btn.setStyleSheet(self._primary_btn_style(c))
        register_btn.clicked.connect(self._handle_register)
        layout.addWidget(register_btn)
        layout.addSpacing(20)

        footer = QHBoxLayout()
        footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        has_account = QLabel("Already have an account?")
        has_account.setStyleSheet(f"color: {c['text_muted']}; font-size: 13px; background: transparent;")
        footer.addWidget(has_account)
        login_link = QPushButton("Sign in")
        login_link.setCursor(Qt.CursorShape.PointingHandCursor)
        login_link.setStyleSheet(self._inline_link_style(c))
        login_link.clicked.connect(lambda: self.stacked.slide_to(0))
        footer.addWidget(login_link)
        layout.addLayout(footer)

        layout.addStretch()
        return page

    # ── Forgot Password Page ──

    def _create_forgot_page(self) -> QWidget:
        c = self.theme.get_colors()
        page = QWidget()
        page.setStyleSheet("background: transparent;")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(40, 24, 40, 36)
        layout.setSpacing(0)

        back_btn = QPushButton("←  Back")
        back_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        back_btn.setStyleSheet(self._link_style(c))
        back_btn.clicked.connect(lambda: self.stacked.slide_to(0))
        layout.addWidget(back_btn)
        layout.addSpacing(16)

        title = QLabel("Reset password")
        title.setStyleSheet(f"font-size: 24px; font-weight: 700; color: {c['text_primary']}; background: transparent; letter-spacing: -0.5px;")
        layout.addWidget(title)
        layout.addSpacing(4)

        subtitle = QLabel("We'll send a reset link to your email")
        subtitle.setStyleSheet(f"font-size: 13px; color: {c['text_secondary']}; background: transparent;")
        layout.addWidget(subtitle)
        layout.addSpacing(28)

        self.forgot_error = QLabel("")
        self.forgot_error.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.forgot_error.setWordWrap(True)
        self.forgot_error.setStyleSheet(f"font-size: 12px; color: {c['error']}; background: transparent; padding: 6px 12px;")
        self.forgot_error.setVisible(False)
        layout.addWidget(self.forgot_error)
        layout.addSpacing(4)

        self.forgot_email = QLineEdit()
        self.forgot_email.setPlaceholderText("Email address")
        self.forgot_email.setStyleSheet(self._input_style(c))
        self.forgot_email.returnPressed.connect(self._handle_forgot)
        layout.addWidget(self.forgot_email)
        layout.addSpacing(24)

        reset_btn = QPushButton("Send reset link")
        reset_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        reset_btn.setStyleSheet(self._primary_btn_style(c))
        reset_btn.clicked.connect(self._handle_forgot)
        layout.addWidget(reset_btn)

        layout.addStretch()
        return page

    # ── Shared Styles ──

    @staticmethod
    def _input_style(c) -> str:
        return f"""
            QLineEdit {{
                background: {c['input_bg']};
                border: 1px solid {c['border']};
                border-radius: 12px;
                padding: 14px 16px;
                font-size: 14px;
                color: {c['text_primary']};
                min-height: 20px;
            }}
            QLineEdit:focus {{
                border: 1px solid {c['accent']};
                background: {c['bg_primary']};
            }}
            QLineEdit:hover {{
                border: 1px solid {c['accent']};
            }}
            QLineEdit::placeholder {{
                color: {c['text_muted']};
            }}
        """

    @staticmethod
    def _primary_btn_style(c) -> str:
        return f"""
            QPushButton {{
                background: {c['accent']};
                color: #ffffff;
                border: none;
                border-radius: 12px;
                padding: 14px;
                font-size: 15px;
                font-weight: 600;
                min-height: 20px;
            }}
            QPushButton:hover {{
                background: {c['accent_hover']};
            }}
            QPushButton:pressed {{
                background: {c['accent']};
            }}
        """

    @staticmethod
    def _link_style(c) -> str:
        return f"""
            QPushButton {{
                background: transparent;
                border: none;
                color: {c['text_muted']};
                font-size: 13px;
                padding: 4px 0;
            }}
            QPushButton:hover {{
                color: {c['accent']};
            }}
        """

    @staticmethod
    def _inline_link_style(c) -> str:
        return f"""
            QPushButton {{
                background: transparent;
                border: none;
                color: {c['accent']};
                font-size: 13px;
                font-weight: 600;
                padding: 0 2px;
            }}
            QPushButton:hover {{
                color: {c['accent_hover']};
            }}
        """

    # ── Handlers ──

    def _handle_login(self):
        self.login_error.setVisible(False)
        username = self.login_email.text().strip()
        password = self.login_password.text()
        if not username or not password:
            self.login_error.setText("Please fill in all fields")
            self.login_error.setVisible(True)
            return
        success, msg = self.auth.login(username, password)
        if success:
            self.login_successful.emit(self.auth.current_user)
            self.accept()
        else:
            self.login_error.setText(msg)
            self.login_error.setVisible(True)

    def _handle_register(self):
        self.register_error.setVisible(False)
        username = self.register_username.text().strip()
        email = self.register_email.text().strip()
        password = self.register_password.text()
        confirm = self.register_confirm.text()
        if not all([username, email, password, confirm]):
            self.register_error.setText("Please fill in all fields")
            self.register_error.setVisible(True)
            return
        if password != confirm:
            self.register_error.setText("Passwords do not match")
            self.register_error.setVisible(True)
            return
        success, msg = self.auth.register(username, email, password)
        if success:
            from PyQt6.QtWidgets import QMessageBox
            QMessageBox.information(self, "Success", msg)
            self.stacked.slide_to(0)
            self.login_email.setText(email)
        else:
            self.register_error.setText(msg)
            self.register_error.setVisible(True)

    def _handle_forgot(self):
        self.forgot_error.setVisible(False)
        email = self.forgot_email.text().strip()
        if not email:
            self.forgot_error.setText("Please enter your email")
            self.forgot_error.setVisible(True)
            return
        success, msg = self.auth.request_password_reset(email)
        from PyQt6.QtWidgets import QMessageBox
        QMessageBox.information(self, "Password Reset", msg)
        self.stacked.slide_to(0)

    def mousePressEvent(self, event):
        self._drag_pos = event.globalPosition().toPoint()

    def mouseMoveEvent(self, event):
        if hasattr(self, '_drag_pos'):
            self.move(self.pos() + event.globalPosition().toPoint() - self._drag_pos)
            self._drag_pos = event.globalPosition().toPoint()
