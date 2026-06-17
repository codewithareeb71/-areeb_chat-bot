from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QTextEdit, QFrame, QFileDialog, QMessageBox,
    QTabWidget, QWidget, QSizePolicy, QInputDialog, QComboBox,
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QPixmap, QFont, QIcon
from ui.theme_manager import ThemeManager
from auth.auth_manager import AuthManager
from database.database import DatabaseManager
import os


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
        self.setWindowTitle("Profile Settings")
        self.setMinimumSize(500, 600)
        self.setStyleSheet(
            f"QDialog {{ background: {self.theme.get_colors()['bg_primary']}; }}"
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        header = QHBoxLayout()
        title = QLabel("Profile Settings")
        title.setStyleSheet(
            f"font-size: 22px; font-weight: 700; color: {self.theme.get_colors()['text_primary']};"
        )
        header.addWidget(title)
        header.addStretch()

        close_btn = QPushButton("✕")
        close_btn.setFixedSize(32, 32)
        close_btn.clicked.connect(self.close)
        header.addWidget(close_btn)
        layout.addLayout(header)

        tabs = QTabWidget()
        tabs.setStyleSheet(
            f"""
            QTabWidget::pane {{
                background: {self.theme.get_colors()['bg_primary']};
                border: none;
            }}
            QTabBar::tab {{
                background: transparent;
                color: {self.theme.get_colors()['text_secondary']};
                padding: 8px 20px;
                font-size: 13px;
                border-bottom: 2px solid transparent;
            }}
            QTabBar::tab:selected {{
                color: {self.theme.get_colors()['accent']};
                border-bottom: 2px solid {self.theme.get_colors()['accent']};
            }}
            """
        )

        tabs.addTab(self._create_profile_tab(), "Profile")
        tabs.addTab(self._create_account_tab(), "Account")
        tabs.addTab(self._create_preferences_tab(), "Preferences")
        layout.addWidget(tabs)

    def _create_profile_tab(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(12)

        avatar_layout = QHBoxLayout()
        avatar_layout.addStretch()

        self.avatar_btn = QPushButton()
        self.avatar_btn.setFixedSize(96, 96)
        self.avatar_btn.setStyleSheet(
            f"""
            QPushButton {{
                background: {self.theme.get_colors()['bg_surface']};
                border: 2px dashed {self.theme.get_colors()['border']};
                border-radius: 48px;
                font-size: 36px;
                color: {self.theme.get_colors()['text_muted']};
            }}
            QPushButton:hover {{
                border: 2px dashed {self.theme.get_colors()['accent']};
            }}
            """
        )
        self.avatar_btn.setText("📷")
        self.avatar_btn.clicked.connect(self._change_avatar)
        avatar_layout.addWidget(self.avatar_btn)
        avatar_layout.addStretch()
        layout.addLayout(avatar_layout)

        layout.addWidget(QLabel("Display Name"))
        self.display_name_input = QLineEdit()
        self.display_name_input.setPlaceholderText("Your display name")
        layout.addWidget(self.display_name_input)

        layout.addWidget(QLabel("Bio"))
        self.bio_input = QTextEdit()
        self.bio_input.setPlaceholderText("Tell us about yourself...")
        self.bio_input.setMaximumHeight(100)
        layout.addWidget(self.bio_input)

        layout.addWidget(QLabel("Location"))
        self.location_input = QLineEdit()
        self.location_input.setPlaceholderText("Your location")
        layout.addWidget(self.location_input)

        save_btn = QPushButton("Save Profile")
        save_btn.clicked.connect(self._save_profile)
        layout.addWidget(save_btn)

        layout.addStretch()
        return page

    def _create_account_tab(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(12)

        layout.addWidget(QLabel("Username"))
        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("Username")
        layout.addWidget(self.username_input)

        layout.addWidget(QLabel("Email"))
        self.email_label = QLabel()
        self.email_label.setStyleSheet(
            f"color: {self.theme.get_colors()['text_secondary']}; font-size: 14px;"
        )
        layout.addWidget(self.email_label)

        update_username_btn = QPushButton("Update Username")
        update_username_btn.clicked.connect(self._update_username)
        layout.addWidget(update_username_btn)

        layout.addSpacing(20)

        layout.addWidget(QLabel("Change Password"))
        layout.addWidget(QLabel("Current Password"))
        self.current_pwd = QLineEdit()
        self.current_pwd.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addWidget(self.current_pwd)

        layout.addWidget(QLabel("New Password"))
        self.new_pwd = QLineEdit()
        self.new_pwd.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addWidget(self.new_pwd)

        change_pwd_btn = QPushButton("Change Password")
        change_pwd_btn.clicked.connect(self._change_password)
        layout.addWidget(change_pwd_btn)

        layout.addSpacing(20)

        delete_btn = QPushButton("Delete Account")
        delete_btn.setObjectName("dangerBtn")
        delete_btn.clicked.connect(self._delete_account)
        layout.addWidget(delete_btn)

        layout.addStretch()
        return page

    def _create_preferences_tab(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(12)

        layout.addWidget(QLabel("Theme"))
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["dark", "light"])
        layout.addWidget(self.theme_combo)

        layout.addWidget(QLabel("Default Model"))
        self.model_combo = QComboBox()
        models = self.db.fetch_all("SELECT name, display_name FROM ai_models WHERE is_available = 1")
        for m in models:
            self.model_combo.addItem(m["display_name"], m["name"])
        layout.addWidget(self.model_combo)

        save_prefs_btn = QPushButton("Save Preferences")
        save_prefs_btn.clicked.connect(self._save_preferences)
        layout.addWidget(save_prefs_btn)

        layout.addStretch()
        return page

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
            self,
            "Delete Account",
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
