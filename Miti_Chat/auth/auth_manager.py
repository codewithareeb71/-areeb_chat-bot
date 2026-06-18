import hashlib
import secrets
import re
import logging
import json
from datetime import datetime, timedelta
from typing import Optional, Tuple, Dict, Any, List
from database.database import DatabaseManager

logger = logging.getLogger(__name__)

EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")
USERNAME_REGEX = re.compile(r"^[a-zA-Z0-9_]{3,32}$")


class AuthManager:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self.db = DatabaseManager()
        self._current_user: Optional[Dict[str, Any]] = None

    @property
    def current_user(self) -> Optional[Dict[str, Any]]:
        return self._current_user

    @current_user.setter
    def current_user(self, value: Optional[Dict[str, Any]]):
        self._current_user = value

    def is_authenticated(self) -> bool:
        return self._current_user is not None

    def register(
        self, username: str, email: str, password: str
    ) -> Tuple[bool, str]:
        if not USERNAME_REGEX.match(username):
            return False, "Username must be 3-32 characters (letters, numbers, underscores)"

        if not EMAIL_REGEX.match(email):
            return False, "Invalid email format"

        if len(password) < 8:
            return False, "Password must be at least 8 characters"

        existing = self.db.fetch_one(
            "SELECT id FROM users WHERE username = ? OR email = ?", (username, email)
        )
        if existing:
            return False, "Username or email already exists"

        password_hash = self._hash_password(password)
        verification_token = secrets.token_urlsafe(32)

        user_id = self.db.insert(
            """INSERT INTO users (username, email, password_hash, verification_token)
               VALUES (?, ?, ?, ?)""",
            (username, email, password_hash, verification_token),
        )

        self.db.insert(
            """INSERT INTO user_profiles (user_id, display_name)
               VALUES (?, ?)""",
            (user_id, username),
        )

        logger.info(f"User registered: {username} (ID: {user_id})")
        return True, "Registration successful. Please check your email to verify."

    def login(
        self, username_or_email: str, password: str, remember_me: bool = False
    ) -> Tuple[bool, str]:
        user = self.db.fetch_one(
            """SELECT id, username, email, password_hash, is_active, is_verified
               FROM users WHERE username = ? OR email = ?""",
            (username_or_email, username_or_email),
        )

        if not user:
            return False, "Invalid credentials"

        if not user["is_active"]:
            return False, "Account is deactivated"

        if not self._verify_password(password, user["password_hash"]):
            return False, "Invalid credentials"

        self.db.update(
            "UPDATE users SET last_login = ? WHERE id = ?",
            (datetime.now().isoformat(), user["id"]),
        )

        self._current_user = user
        logger.info(f"User logged in: {user['username']} (ID: {user['id']})")
        return True, "Login successful"

    def logout(self):
        if self._current_user:
            logger.info(f"User logged out: {self._current_user['username']}")
        self._current_user = None

    def change_password(
        self, user_id: int, current_password: str, new_password: str
    ) -> Tuple[bool, str]:
        user = self.db.fetch_one(
            "SELECT password_hash FROM users WHERE id = ?", (user_id,)
        )
        if not user:
            return False, "User not found"

        if not self._verify_password(current_password, user["password_hash"]):
            return False, "Current password is incorrect"

        if len(new_password) < 8:
            return False, "New password must be at least 8 characters"

        password_hash = self._hash_password(new_password)
        self.db.update(
            "UPDATE users SET password_hash = ?, updated_at = ? WHERE id = ?",
            (password_hash, datetime.now().isoformat(), user_id),
        )

        logger.info(f"Password changed for user ID: {user_id}")
        return True, "Password changed successfully"

    def request_password_reset(self, email: str) -> Tuple[bool, str]:
        user = self.db.fetch_one(
            "SELECT id FROM users WHERE email = ?", (email,)
        )
        if not user:
            return True, "If the email exists, a reset link has been sent"

        token = secrets.token_urlsafe(32)
        expires = (datetime.now() + timedelta(hours=1)).isoformat()

        self.db.update(
            """UPDATE users SET reset_token = ?, reset_token_expires = ?
               WHERE id = ?""",
            (token, expires, user["id"]),
        )

        logger.info(f"Password reset requested for email: {email}")
        return True, "If the email exists, a reset link has been sent"

    def reset_password(self, token: str, new_password: str) -> Tuple[bool, str]:
        if len(new_password) < 8:
            return False, "Password must be at least 8 characters"

        user = self.db.fetch_one(
            """SELECT id FROM users
               WHERE reset_token = ? AND reset_token_expires > ?""",
            (token, datetime.now().isoformat()),
        )

        if not user:
            return False, "Invalid or expired reset token"

        password_hash = self._hash_password(new_password)
        self.db.update(
            """UPDATE users SET password_hash = ?, reset_token = NULL,
               reset_token_expires = NULL, updated_at = ? WHERE id = ?""",
            (password_hash, datetime.now().isoformat(), user["id"]),
        )

        logger.info(f"Password reset completed for user ID: {user['id']}")
        return True, "Password reset successful"

    def verify_email(self, token: str) -> Tuple[bool, str]:
        user = self.db.fetch_one(
            "SELECT id FROM users WHERE verification_token = ?", (token,)
        )
        if not user:
            return False, "Invalid verification token"

        self.db.update(
            """UPDATE users SET is_verified = 1, verification_token = NULL,
               updated_at = ? WHERE id = ?""",
            (datetime.now().isoformat(), user["id"]),
        )

        logger.info(f"Email verified for user ID: {user['id']}")
        return True, "Email verified successfully"

    def delete_account(self, user_id: int, password: str) -> Tuple[bool, str]:
        user = self.db.fetch_one(
            "SELECT password_hash FROM users WHERE id = ?", (user_id,)
        )
        if not user:
            return False, "User not found"

        if not self._verify_password(password, user["password_hash"]):
            return False, "Password is incorrect"

        self.db.delete("DELETE FROM users WHERE id = ?", (user_id,))
        self._current_user = None

        logger.info(f"Account deleted for user ID: {user_id}")
        return True, "Account deleted successfully"

    def get_user_by_id(self, user_id: int) -> Optional[Dict[str, Any]]:
        user = self.db.fetch_one(
            """SELECT id, username, email, is_active, is_verified,
                      last_login, created_at
               FROM users WHERE id = ?""",
            (user_id,),
        )
        if user:
            profile = self.db.fetch_one(
                "SELECT * FROM user_profiles WHERE user_id = ?", (user_id,)
            )
            if profile:
                user["profile"] = profile
            user["settings"] = self.get_user_settings(user_id)
        return user

    def update_profile(
        self, user_id: int, **kwargs
    ) -> Tuple[bool, str]:
        allowed = {"display_name", "bio", "location", "avatar_path", "theme_preference"}
        updates = {k: v for k, v in kwargs.items() if k in allowed}

        if not updates:
            return False, "No valid fields to update"

        set_clause = ", ".join(f"{k} = ?" for k in updates.keys())
        values = list(updates.values()) + [datetime.now().isoformat(), user_id]

        self.db.update(
            f"UPDATE user_profiles SET {set_clause}, updated_at = ? WHERE user_id = ?",
            tuple(values),
        )

        logger.info(f"Profile updated for user ID: {user_id}")
        return True, "Profile updated successfully"

    def update_username(
        self, user_id: int, new_username: str
    ) -> Tuple[bool, str]:
        if not USERNAME_REGEX.match(new_username):
            return False, "Invalid username format"

        existing = self.db.fetch_one(
            "SELECT id FROM users WHERE username = ? AND id != ?",
            (new_username, user_id),
        )
        if existing:
            return False, "Username already taken"

        self.db.update(
            "UPDATE users SET username = ?, updated_at = ? WHERE id = ?",
            (new_username, datetime.now().isoformat(), user_id),
        )

        return True, "Username updated successfully"

    def get_user_settings(self, user_id: int) -> Dict[str, str]:
        rows = self.db.fetch_all(
            "SELECT key, value FROM settings WHERE user_id = ?", (user_id,)
        )
        defaults = {
            "theme": "dark",
            "font_size": "14",
            "model": "llama3",
            "temperature": "0.7",
            "max_tokens": "2048",
            "auto_save": "true",
            "enter_send": "true",
            "language": "en",
        }
        for row in rows:
            defaults[row["key"]] = row["value"]
        return defaults

    def save_user_setting(self, user_id: int, key: str, value: str):
        self.db.execute(
            """INSERT INTO settings (user_id, key, value) VALUES (?, ?, ?)
               ON CONFLICT(user_id, key) DO UPDATE SET value = excluded.value""",
            (user_id, key, value),
        )

    def get_user_chats(
        self, user_id: int, limit: int = 100, offset: int = 0
    ) -> List[Dict[str, Any]]:
        return self.db.fetch_all(
            """SELECT c.*, (SELECT content FROM messages WHERE chat_id = c.id
                ORDER BY created_at DESC LIMIT 1) as last_message
               FROM chats c WHERE c.user_id = ? AND c.is_archived = 0
               ORDER BY c.is_pinned DESC, c.updated_at DESC
               LIMIT ? OFFSET ?""",
            (user_id, limit, offset),
        )

    def create_chat(
        self, user_id: int, title: str = "New Chat", model: str = "llama3"
    ) -> int:
        return self.db.insert(
            """INSERT INTO chats (user_id, title, model)
               VALUES (?, ?, ?)""",
            (user_id, title, model),
        )

    def update_chat(self, chat_id: int, **kwargs) -> bool:
        allowed = {"title", "model", "category", "is_pinned", "is_archived"}
        updates = {k: v for k, v in kwargs.items() if k in allowed}
        if not updates:
            return False
        set_clause = ", ".join(f"{k} = ?" for k in updates.keys())
        values = list(updates.values()) + [datetime.now().isoformat(), chat_id]
        self.db.update(
            f"UPDATE chats SET {set_clause}, updated_at = ? WHERE id = ?",
            tuple(values),
        )
        return True

    def delete_chat(self, chat_id: int):
        self.db.delete("DELETE FROM chats WHERE id = ?", (chat_id,))

    def get_chat_messages(self, chat_id: int) -> List[Dict[str, Any]]:
        return self.db.fetch_all(
            "SELECT * FROM messages WHERE chat_id = ? ORDER BY created_at ASC",
            (chat_id,),
        )

    def delete_chat_messages(self, chat_id: int):
        self.db.delete("DELETE FROM messages WHERE chat_id = ?", (chat_id,))

    def delete_message(self, message_id: int):
        self.db.delete("DELETE FROM messages WHERE id = ?", (message_id,))

    def add_message(
        self, chat_id: int, role: str, content: str, metadata: Optional[str] = None
    ) -> int:
        msg_id = self.db.insert(
            """INSERT INTO messages (chat_id, role, content, metadata)
               VALUES (?, ?, ?, ?)""",
            (chat_id, role, content, metadata),
        )
        self.db.update(
            "UPDATE chats SET updated_at = ? WHERE id = ?",
            (datetime.now().isoformat(), chat_id),
        )
        return msg_id

    def _hash_password(self, password: str) -> str:
        salt = secrets.token_hex(16)
        pwd_hash = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100000)
        return f"{salt}${pwd_hash.hex()}"

    def _verify_password(self, password: str, stored: str) -> bool:
        try:
            salt, pwd_hash = stored.split("$", 1)
            computed = hashlib.pbkdf2_hmac(
                "sha256", password.encode(), salt.encode(), 100000
            ).hex()
            return computed == pwd_hash
        except Exception:
            return False
