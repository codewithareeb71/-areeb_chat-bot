from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QTextEdit, QFrame, QFileDialog, QMessageBox,
    QTabWidget, QWidget, QInputDialog, QComboBox,
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QPixmap, QIcon
from ui.theme_manager import ThemeManager
from auth.auth_manager import AuthManager
from database.database import DatabaseManager


class ProfileWindow(QDialog):
    profile_updated = pyqtSignal()

    def __init__(self, user_id: int, parent=None):
        super().__init__(parent)
        self.theme = ThemeManager.get_instance()
        self.auth = AuthManager()
        self.db = DatabaseManager()
        self._user_id = user_id
        self._setup_ui()
        self._load_data()

    def _setup_ui(self):
        c = self.theme.get_colors()
        self.setWindowTitle("Profile Settings")
        self.setMinimumSize(520, 620)
        self.setStyleSheet(f"QDialog {{ background: {c['bg_primary']}; }}")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(16)

        header = QHBoxLayout()
        title = QLabel("Profile Settings")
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

        tabs.addTab(self._create_profile_tab(), "Profile")
        tabs.addTab(self._create_account_tab(), "Account")
        tabs.addTab(self._create_preferences_tab(), "Preferences")
        layout.addWidget(tabs)

    def _create_profile_tab(self) -> QWidget:
        c = self.theme.get_colors()
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(12)
        layout.setContentsMargins(8, 16, 8, 8)

        avatar_layout = QHBoxLayout()
        avatar_layout.addStretch()
        self.avatar_btn = QPushButton()
        self.avatar_btn.setFixedSize(96, 96)
        self.avatar_btn.setStyleSheet(f"""
            QPushButton {{
                background: {c['bg_surface']};
                border: 2px dashed {c['border']};
                border-radius: 48px;
                font-size: 36px;
                color: {c['text_muted']};
            }}
            QPushButton:hover {{
                border: 2px dashed {c['accent']};
            }}
        """)
        self.avatar_btn.setText("📷")
        self.avatar_btn.clicked.connect(self._change_avatar)
        avatar_layout.addWidget(self.avatar_btn)
        avatar_layout.addStretch()
        layout.addLayout(avatar_layout)

        name_label = QLabel("Display Name")
        name_label.setStyleSheet(f"font-size: 13px; font-weight: 500; color: {c['text_secondary']}; background: transparent;")
        layout.addWidget(name_label)
        self.display_name_input = QLineEdit()
        self.display_name_input.setPlaceholderText("Your display name")
        self.display_name_input.setStyleSheet(self._input_style(c))
        layout.addWidget(self.display_name_input)

        bio_label = QLabel("Bio")
        bio_label.setStyleSheet(f"font-size: 13px; font-weight: 500; color: {c['text_secondary']}; background: transparent;")
        layout.addWidget(bio_label)
        self.bio_input = QTextEdit()
        self.bio_input.setPlaceholderText("Tell us about yourself...")
        self.bio_input.setMaximumHeight(100)
        self.bio_input.setStyleSheet(self._input_style(c))
        layout.addWidget(self.bio_input)

        loc_label = QLabel("Location")
        loc_label.setStyleSheet(f"font-size: 13px; font-weight: 500; color: {c['text_secondary']}; background: transparent;")
        layout.addWidget(loc_label)
        self.location_input = QLineEdit()
        self.location_input.setPlaceholderText("Your location")
        self.location_input.setStyleSheet(self._input_style(c))
        layout.addWidget(self.location_input)

        layout.addSpacing(8)
        save_btn = QPushButton("Save Profile")
        save_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        save_btn.clicked.connect(self._save_profile)
        layout.addWidget(save_btn)

        layout.addStretch()
        return page

    def _create_account_tab(self) -> QWidget:
        c = self.theme.get_colors()
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(12)
        layout.setContentsMargins(8, 16, 8, 8)

        uname_label = QLabel("Username")
        uname_label.setStyleSheet(f"font-size: 13px; font-weight: 500; color: {c['text_secondary']}; background: transparent;")
        layout.addWidget(uname_label)
        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("Username")
        self.username_input.setStyleSheet(self._input_style(c))
        layout.addWidget(self.username_input)

        email_label = QLabel("Email")
        email_label.setStyleSheet(f"font-size: 13px; font-weight: 500; color: {c['text_secondary']}; background: transparent;")
        layout.addWidget(email_label)
        self.email_label = QLabel()
        self.email_label.setStyleSheet(f"color: {c['text_secondary']}; font-size: 14px; background: transparent; padding: 8px 0;")
        layout.addWidget(self.email_label)

        update_uname_btn = QPushButton("Update Username")
        update_uname_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        update_uname_btn.clicked.connect(self._update_username)
        layout.addWidget(update_uname_btn)

        layout.addSpacing(16)
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet(f"background: {c['border']}; max-height: 1px;")
        layout.addWidget(sep)
        layout.addSpacing(8)

        pwd_label = QLabel("Change Password")
        pwd_label.setStyleSheet(f"font-size: 15px; font-weight: 600; color: {c['text_primary']}; background: transparent;")
        layout.addWidget(pwd_label)

        cur_pwd_label = QLabel("Current Password")
        cur_pwd_label.setStyleSheet(f"font-size: 13px; font-weight: 500; color: {c['text_secondary']}; background: transparent;")
        layout.addWidget(cur_pwd_label)
        self.current_pwd = QLineEdit()
        self.current_pwd.setEchoMode(QLineEdit.EchoMode.Password)
        self.current_pwd.setStyleSheet(self._input_style(c))
        layout.addWidget(self.current_pwd)

        new_pwd_label = QLabel("New Password")
        new_pwd_label.setStyleSheet(f"font-size: 13px; font-weight: 500; color: {c['text_secondary']}; background: transparent;")
        layout.addWidget(new_pwd_label)
        self.new_pwd = QLineEdit()
        self.new_pwd.setEchoMode(QLineEdit.EchoMode.Password)
        self.new_pwd.setStyleSheet(self._input_style(c))
        layout.addWidget(self.new_pwd)

        change_pwd_btn = QPushButton("Change Password")
        change_pwd_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        change_pwd_btn.clicked.connect(self._change_password)
        layout.addWidget(change_pwd_btn)

        layout.addSpacing(16)
        sep2 = QFrame()
        sep2.setFrameShape(QFrame.Shape.HLine)
        sep2.setStyleSheet(f"background: {c['border']}; max-height: 1px;")
        layout.addWidget(sep2)
        layout.addSpacing(8)

        delete_btn = QPushButton("Delete Account")
        delete_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        delete_btn.setStyleSheet(f"""
            QPushButton {{
                background: {c['error']}; border: none; border-radius: 10px;
                padding: 10px 22px; font-size: 14px; font-weight: 600; color: #ffffff;
            }}
            QPushButton:hover {{ background: #dc2626; }}
        """)
        delete_btn.clicked.connect(self._delete_account)
        layout.addWidget(delete_btn)

        layout.addStretch()
        return page

    def _create_preferences_tab(self) -> QWidget:
        c = self.theme.get_colors()
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(12)
        layout.setContentsMargins(8, 16, 8, 8)

        theme_label = QLabel("Theme")
        theme_label.setStyleSheet(f"font-size: 13px; font-weight: 500; color: {c['text_secondary']}; background: transparent;")
        layout.addWidget(theme_label)
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["dark", "light"])
        layout.addWidget(self.theme_combo)

        model_label = QLabel("Default Model")
        model_label.setStyleSheet(f"font-size: 13px; font-weight: 500; color: {c['text_secondary']}; background: transparent;")
        layout.addWidget(model_label)
        self.model_combo = QComboBox()
        models = self.db.fetch_all("SELECT name, display_name FROM ai_models WHERE is_available = 1")
        for m in models:
            self.model_combo.addItem(m["display_name"], m["name"])
        layout.addWidget(self.model_combo)

        layout.addSpacing(16)
        save_prefs_btn = QPushButton("Save Preferences")
        save_prefs_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        save_prefs_btn.clicked.connect(self._save_preferences)
        layout.addWidget(save_prefs_btn)

        layout.addStretch()
        return page

    def _input_style(self, c) -> str:
        return f"""
            QLineEdit, QTextEdit {{
                background: {c['input_bg']};
                border: 1.5px solid {c['border']};
                border-radius: 10px;
                padding: 10px 14px;
                font-size: 14px;
                color: {c['text_primary']};
                min-height: 20px;
            }}
            QLineEdit:focus, QTextEdit:focus {{
                border: 1.5px solid {c['accent']};
            }}
            QLineEdit::placeholder, QTextEdit::placeholder {{
                color: {c['text_muted']};
            }}
        """

    def _load_data(self):
        user = self.auth.get_user_by_id(self._user_id)
        if not user:
            return

        self.username_input.setText(user.get("username", ""))
        self.email_label.setText(user.get("email", ""))

        profile = user.get("profile", {})
        if profile:
            self.display_name_input.setText(profile.get("display_name", ""))
            self.bio_input.setPlainText(profile.get("bio", ""))
            self.location_input.setText(profile.get("location", ""))
            theme = profile.get("theme_preference", "dark")
            idx = self.theme_combo.findText(theme)
            if idx >= 0:
                self.theme_combo.setCurrentIndex(idx)

        settings = user.get("settings", {})
        model = settings.get("model", "llama3")
        for i in range(self.model_combo.count()):
            if self.model_combo.itemData(i) == model:
                self.model_combo.setCurrentIndex(i)
                break

    def _save_profile(self):
        success, msg = self.auth.update_profile(
            self._user_id,
            display_name=self.display_name_input.text().strip(),
            bio=self.bio_input.toPlainText().strip(),
            location=self.location_input.text().strip(),
        )
        if success:
            QMessageBox.information(self, "Success", msg)
            self.profile_updated.emit()
        else:
            QMessageBox.warning(self, "Error", msg)

    def _update_username(self):
        new_username = self.username_input.text().strip()
        if not new_username:
            return
        success, msg = self.auth.update_username(self._user_id, new_username)
        if success:
            QMessageBox.information(self, "Success", msg)
            self.profile_updated.emit()
        else:
            QMessageBox.warning(self, "Error", msg)

    def _change_password(self):
        current = self.current_pwd.text()
        new = self.new_pwd.text()
        if not current or not new:
            QMessageBox.warning(self, "Error", "Please fill in all fields")
            return
        success, msg = self.auth.change_password(self._user_id, current, new)
        if success:
            QMessageBox.information(self, "Success", msg)
            self.current_pwd.clear()
            self.new_pwd.clear()
        else:
            QMessageBox.warning(self, "Error", msg)

    def _delete_account(self):
        reply = QMessageBox.warning(
            self, "Delete Account",
            "Are you sure? This action cannot be undone.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        password, ok = QInputDialog.getText(self, "Confirm", "Enter your password:", QLineEdit.EchoMode.Password)
        if not ok:
            return
        success, msg = self.auth.delete_account(self._user_id, password)
        if success:
            QMessageBox.information(self, "Account Deleted", msg)
            self.profile_updated.emit()
            self.accept()
        else:
            QMessageBox.warning(self, "Error", msg)

    def _save_preferences(self):
        theme = self.theme_combo.currentText()
        model = self.model_combo.currentData()
        self.auth.update_profile(self._user_id, theme_preference=theme)
        self.auth.save_user_setting(self._user_id, "model", model)
        self.theme.set_theme(theme)
        QMessageBox.information(self, "Success", "Preferences saved")

    def _change_avatar(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Choose Avatar", "", "Images (*.png *.jpg *.jpeg)"
        )
        if file_path:
            pixmap = QPixmap(file_path)
            if not pixmap.isNull():
                self.avatar_btn.setIcon(QIcon(pixmap.scaled(96, 96, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)))
                self.avatar_btn.setText("")
                self.auth.update_profile(self._user_id, avatar_path=file_path)
                self.profile_updated.emit()
