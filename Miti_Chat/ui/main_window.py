from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout,
    QMessageBox, QInputDialog, QApplication, QDialog,
)
from PyQt6.QtCore import Qt, QTimer
from ui.theme_manager import ThemeManager
from ui.sidebar_widget import SidebarWidget
from ui.chat_widget import ChatWidget
from ui.auth_window import AuthWindow
from ui.profile_window import ProfileWindow
from auth.auth_manager import AuthManager
from database.database import DatabaseManager
from settings.settings_manager import SettingsManager
from services.export_service import ExportService
from typing import Optional


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.theme = ThemeManager.get_instance()
        self.auth = AuthManager()
        self.db = DatabaseManager()
        self.settings = SettingsManager()
        self.export_service = ExportService()

        self._setup_window()
        self._setup_ui()

        self.theme.theme_changed.connect(self._refresh_theme)
        QTimer.singleShot(100, self._show_auth)

    def _setup_window(self):
        self.setWindowTitle("Miti_Chat AI")
        self.setMinimumSize(1200, 800)
        self.resize(1400, 900)
        self._apply_theme()

    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.sidebar = SidebarWidget()
        self.sidebar.chat_selected.connect(self._on_chat_selected)
        self.sidebar.new_chat_requested.connect(self._on_new_chat)
        self.sidebar.rename_chat_requested.connect(self._on_rename_chat)
        self.sidebar.delete_chat_requested.connect(self._on_delete_chat)
        self.sidebar.pin_chat_requested.connect(self._on_pin_chat)
        self.sidebar.settings_requested.connect(self._show_settings)
        self.sidebar.profile_requested.connect(self._show_profile)
        self.sidebar.theme_toggled.connect(self._on_theme_toggle)
        self.sidebar.logout_requested.connect(self._on_logout)
        layout.addWidget(self.sidebar)

        self.chat_widget = ChatWidget()
        self.chat_widget.chat_title_changed.connect(self._refresh_sidebar)
        layout.addWidget(self.chat_widget)

    def _apply_theme(self):
        self.setPalette(self.theme.get_palette())
        self.setStyleSheet(self.theme.get_stylesheet())

    def _refresh_theme(self):
        self._apply_theme()
        self.sidebar.refresh_theme()

    def _show_auth(self):
        auth_window = AuthWindow(self)
        auth_window.login_successful.connect(self._on_login_success)
        if auth_window.exec() == QDialog.DialogCode.Accepted:
            self._on_login_success(self.auth.current_user)
        else:
            QApplication.quit()

    def _on_login_success(self, user):
        self._refresh_sidebar()
        theme = self.auth.get_user_settings(user["id"]).get("theme", "dark")
        self.theme.set_theme(theme)
        self._apply_theme()
        if self.settings.get("backup_enabled"):
            from database.database import backup_database
            backup_database()

    def _on_theme_toggle(self):
        self._refresh_theme()

    def _on_chat_selected(self, chat_id: int):
        chat = self.db.fetch_one("SELECT * FROM chats WHERE id = ?", (chat_id,))
        if chat:
            self.chat_widget.set_chat(chat_id, chat["title"], chat.get("model", "llama3"))

    def _on_new_chat(self):
        if not self.auth.current_user:
            return
        chat_id = self.auth.create_chat(self.auth.current_user["id"])
        self._refresh_sidebar()
        self.chat_widget.set_chat(
            chat_id, "New Chat",
            self.auth.get_user_settings(self.auth.current_user["id"]).get("model", "llama3"),
        )
        self.sidebar.set_current_chat(chat_id)

    def _on_rename_chat(self, chat_id: int, new_title: str):
        self.auth.update_chat(chat_id, title=new_title)
        self._refresh_sidebar()

    def _on_delete_chat(self, chat_id: int):
        reply = QMessageBox.question(
            self, "Delete Chat", "Are you sure you want to delete this chat?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.auth.delete_chat(chat_id)
            self._refresh_sidebar()
            if self.chat_widget._current_chat_id == chat_id:
                self.chat_widget._current_chat_id = None
                self.chat_widget._clear_chat()

    def _on_pin_chat(self, chat_id: int, is_pinned: bool):
        self.auth.update_chat(chat_id, is_pinned=is_pinned)
        self._refresh_sidebar()

    def _refresh_sidebar(self):
        if self.auth.current_user:
            chats = self.auth.get_user_chats(self.auth.current_user["id"])
            self.sidebar.set_chats(chats)

    def _show_settings(self):
        from ui.settings_window import SettingsWindow
        sw = SettingsWindow(self)
        sw.exec()

    def _show_profile(self):
        if not self.auth.current_user:
            return
        pw = ProfileWindow(self.auth.current_user["id"], self)
        pw.profile_updated.connect(self._refresh_sidebar)
        pw.exec()

    def _on_logout(self):
        reply = QMessageBox.question(
            self, "Sign Out", "Are you sure you want to sign out?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.auth.logout()
            self.chat_widget._current_chat_id = None
            self.chat_widget._clear_chat()
            self.sidebar.set_chats([])
            QTimer.singleShot(100, self._show_auth)

    def closeEvent(self, event):
        if self.settings.get("backup_enabled"):
            try:
                from database.database import backup_database
                backup_database()
            except Exception:
                pass
        event.accept()
