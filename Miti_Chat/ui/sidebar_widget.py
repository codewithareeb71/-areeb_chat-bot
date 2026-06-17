from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QListWidget, QListWidgetItem, QLineEdit, QFrame, QMenu,
)
from PyQt6.QtCore import Qt, pyqtSignal, QSize
from PyQt6.QtGui import QAction
from ui.theme_manager import ThemeManager
from typing import List, Dict, Any, Optional


class SidebarWidget(QFrame):
    chat_selected = pyqtSignal(int)
    new_chat_requested = pyqtSignal()
    rename_chat_requested = pyqtSignal(int, str)
    delete_chat_requested = pyqtSignal(int)
    pin_chat_requested = pyqtSignal(int, bool)
    settings_requested = pyqtSignal()
    profile_requested = pyqtSignal()
    theme_toggled = pyqtSignal()
    logout_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.theme = ThemeManager.get_instance()
        self._chats: List[Dict[str, Any]] = []
        self._current_chat_id: Optional[int] = None
        self._setup_ui()

    def _setup_ui(self):
        colors = self.theme.get_colors()

        self.setFixedWidth(280)
        self.setStyleSheet(f"""
            SidebarWidget {{
                background: {colors['sidebar_bg']};
                border-right: 1px solid {colors['border']};
            }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        top = QFrame()
        top_layout = QVBoxLayout(top)
        top_layout.setContentsMargins(14, 16, 14, 8)
        top_layout.setSpacing(10)

        header = QHBoxLayout()
        title = QLabel("Miti_Chat")
        title.setStyleSheet(
            f"font-size: 18px; font-weight: 700; color: {colors['text_primary']}; background: transparent; letter-spacing: -0.3px;"
        )
        header.addWidget(title)
        header.addStretch()

        new_btn = QPushButton("✕")
        new_btn.setFixedSize(34, 34)
        new_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        new_btn.setToolTip("New chat")
        new_btn.setStyleSheet(f"""
            QPushButton {{
                background: {colors['accent']}; border: none; border-radius: 17px;
                font-size: 16px; font-weight: 300; color: #ffffff;
                transform: rotate(45deg);
            }}
            QPushButton:hover {{ background: {colors['accent_hover']}; }}
        """)
        new_btn.clicked.connect(self.new_chat_requested.emit)
        header.addWidget(new_btn)
        top_layout.addLayout(header)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.setStyleSheet(f"""
            QLineEdit {{
                background: {colors['input_bg']}; border: 1px solid transparent;
                border-radius: 8px; padding: 8px 12px 8px 32px;
                font-size: 13px; color: {colors['text_primary']};
            }}
            QLineEdit:focus {{
                border: 1px solid {colors['accent']};
                background: {colors['bg_primary']};
            }}
            QLineEdit:hover {{
                border: 1px solid {colors['border']};
            }}
            QLineEdit::placeholder {{ color: {colors['text_muted']}; }}
        """)
        self.search_input.textChanged.connect(self._filter_chats)
        top_layout.addWidget(self.search_input)

        layout.addWidget(top)

        section = QLabel("  Chat History")
        section.setFixedHeight(32)
        section.setStyleSheet(f"""
            font-size: 11px; font-weight: 600; color: {colors['text_muted']};
            background: transparent; padding: 0 18px;
            letter-spacing: 0.5px; text-transform: uppercase;
        """)
        layout.addWidget(section)

        self.chat_list = QListWidget()
        self.chat_list.setStyleSheet(f"""
            QListWidget {{
                background: transparent; border: none; outline: none;
                padding: 2px 6px;
            }}
            QListWidget::item {{
                padding: 0; border-radius: 8px; margin: 1px 0;
            }}
            QListWidget::item:hover {{
                background: {colors['sidebar_hover']};
            }}
            QListWidget::item:selected {{
                background: {colors['sidebar_active']};
            }}
        """)
        self.chat_list.itemClicked.connect(self._on_chat_clicked)
        self.chat_list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.chat_list.customContextMenuRequested.connect(self._show_context_menu)
        layout.addWidget(self.chat_list, 1)

        bottom = QFrame()
        bottom.setStyleSheet(f"background: transparent; border-top: 1px solid {colors['border']};")
        bottom_layout = QVBoxLayout(bottom)
        bottom_layout.setContentsMargins(8, 6, 8, 10)
        bottom_layout.setSpacing(2)

        theme_icon = "☀️" if self.theme.current_theme == "dark" else "🌙"
        theme_label = "Light mode" if self.theme.current_theme == "dark" else "Dark mode"

        theme_btn = self._nav_btn(f"{theme_icon}  {theme_label}", "Switch theme")
        theme_btn.clicked.connect(self._toggle_theme)
        bottom_layout.addWidget(theme_btn)

        settings_btn = self._nav_btn("⚙️  Settings", "Settings")
        settings_btn.clicked.connect(self.settings_requested.emit)
        bottom_layout.addWidget(settings_btn)

        profile_btn = self._nav_btn("👤  Profile", "Profile")
        profile_btn.clicked.connect(self.profile_requested.emit)
        bottom_layout.addWidget(profile_btn)

        logout_btn = self._nav_btn("🚪  Sign out", "Sign out")
        logout_btn.clicked.connect(self.logout_requested.emit)
        bottom_layout.addWidget(logout_btn)

        layout.addWidget(bottom)

    def _nav_btn(self, text: str, tip: str) -> QPushButton:
        colors = self.theme.get_colors()
        btn = QPushButton(f"  {text}")
        btn.setToolTip(tip)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent; border: none; border-radius: 8px;
                padding: 8px 12px; text-align: left;
                font-size: 13px; color: {colors['text_muted']};
            }}
            QPushButton:hover {{
                background: {colors['sidebar_hover']}; color: {colors['text_primary']};
            }}
        """)
        return btn

    def refresh_theme(self):
        self._setup_ui()

    def set_chats(self, chats: List[Dict[str, Any]]):
        self._chats = chats
        self._refresh_list()

    def set_current_chat(self, chat_id: int):
        self._current_chat_id = chat_id
        self._refresh_list()

    def _refresh_list(self, filter_text: str = ""):
        self.chat_list.clear()
        colors = self.theme.get_colors()
        for chat in self._chats:
            title = chat.get("title", "New Chat")
            if filter_text and filter_text.lower() not in title.lower():
                continue

            is_pinned = chat.get("is_pinned", False)

            item = QListWidgetItem()
            widget = QWidget()
            widget_layout = QHBoxLayout(widget)
            widget_layout.setContentsMargins(10, 7, 10, 7)
            widget_layout.setSpacing(8)

            name_label = QLabel(title)
            name_label.setStyleSheet(
                f"font-size: 13px; font-weight: {'600' if is_pinned else '400'}; "
                f"color: {colors['text_primary']}; background: transparent;"
            )
            name_label.setWordWrap(True)
            widget_layout.addWidget(name_label, 1)

            if is_pinned:
                pin_label = QLabel("📌")
                pin_label.setStyleSheet("font-size: 11px; background: transparent;")
                widget_layout.addWidget(pin_label)

            item.setData(Qt.ItemDataRole.UserRole, chat.get("id"))
            item.setSizeHint(QSize(0, 38))
            self.chat_list.addItem(item)
            self.chat_list.setItemWidget(item, widget)

            if chat.get("id") == self._current_chat_id:
                self.chat_list.setCurrentItem(item)

    def _filter_chats(self, text: str):
        self._refresh_list(text)

    def _on_chat_clicked(self, item: QListWidgetItem):
        chat_id = item.data(Qt.ItemDataRole.UserRole)
        if chat_id:
            self._current_chat_id = chat_id
            self.chat_selected.emit(chat_id)

    def _show_context_menu(self, pos):
        item = self.chat_list.itemAt(pos)
        if not item:
            return
        chat_id = item.data(Qt.ItemDataRole.UserRole)
        chat = next((c for c in self._chats if c.get("id") == chat_id), None)
        if not chat:
            return

        colors = self.theme.get_colors()
        menu = QMenu(self)
        menu.setStyleSheet(f"""
            QMenu {{
                background: {colors['bg_surface']};
                border: 1px solid {colors['border']};
                border-radius: 10px; padding: 6px;
            }}
            QMenu::item {{
                padding: 8px 24px; border-radius: 6px; font-size: 13px;
            }}
            QMenu::item:selected {{
                background: {colors['accent_light']};
            }}
        """)

        rename_action = QAction("✏️  Rename", self)
        rename_action.triggered.connect(lambda: self._rename_chat(chat_id))
        menu.addAction(rename_action)

        pin_label = "📌  Unpin" if chat.get("is_pinned") else "📌  Pin"
        pin_action = QAction(pin_label, self)
        pin_action.triggered.connect(
            lambda: self.pin_chat_requested.emit(chat_id, not chat.get("is_pinned"))
        )
        menu.addAction(pin_action)
        menu.addSeparator()

        delete_action = QAction("🗑️  Delete", self)
        delete_action.triggered.connect(lambda: self.delete_chat_requested.emit(chat_id))
        menu.addAction(delete_action)

        menu.exec(self.chat_list.mapToGlobal(pos))

    def _toggle_theme(self):
        self.theme.toggle()
        self.theme_toggled.emit()

    def _rename_chat(self, chat_id: int):
        chat = next((c for c in self._chats if c.get("id") == chat_id), None)
        if not chat:
            return
        from PyQt6.QtWidgets import QInputDialog
        new_title, ok = QInputDialog.getText(
            self, "Rename Chat", "Chat name:", text=chat.get("title", "")
        )
        if ok and new_title.strip():
            self.rename_chat_requested.emit(chat_id, new_title.strip())
