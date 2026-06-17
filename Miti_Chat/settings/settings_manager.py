import json
import os
import logging
from typing import Dict, Any, Optional
from database.database import DatabaseManager

logger = logging.getLogger(__name__)

CONFIG_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "settings")
CONFIG_FILE = os.path.join(CONFIG_DIR, "app_config.json")
os.makedirs(CONFIG_DIR, exist_ok=True)

DEFAULT_CONFIG = {
    "app_name": "Miti_Chat AI",
    "version": "1.0.0",
    "ollama_host": "http://localhost:11434",
    "theme": "dark",
    "language": "en",
    "font_size": 14,
    "font_family": "Segoe UI",
    "max_context_length": 4096,
    "auto_save": True,
    "enter_to_send": True,
    "show_timestamps": True,
    "animations_enabled": True,
    "notifications_enabled": True,
    "memory_enabled": True,
    "auto_extract_memories": True,
    "default_model": "llama3",
    "temperature": 0.7,
    "top_p": 0.9,
    "max_tokens": 2048,
    "log_level": "INFO",
    "backup_enabled": True,
    "backup_interval_hours": 24,
}


class SettingsManager:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._loaded = False
        return cls._instance

    def __init__(self):
        if self._loaded:
            return
        self._loaded = True
        self.db = DatabaseManager()
        self._settings: Dict[str, Any] = dict(DEFAULT_CONFIG)
        self._load_file_config()

    def _load_file_config(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    file_config = json.load(f)
                    self._settings.update(file_config)
            except Exception as e:
                logger.error(f"Failed to load config file: {e}")

    def save_file_config(self):
        try:
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(self._settings, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save config file: {e}")

    def get(self, key: str, default: Any = None) -> Any:
        return self._settings.get(key, default)

    def set(self, key: str, value: Any):
        self._settings[key] = value
        self.save_file_config()

    def set_multi(self, settings: Dict[str, Any]):
        self._settings.update(settings)
        self.save_file_config()

    def get_all(self) -> Dict[str, Any]:
        return dict(self._settings)

    def reset_to_defaults(self):
        self._settings = dict(DEFAULT_CONFIG)
        self.save_file_config()

    def get_user_settings(self, user_id: int) -> Dict[str, str]:
        return self.db.get_user_settings(user_id) if hasattr(self.db, 'get_user_settings') else {}

    def save_user_setting(self, user_id: int, key: str, value: str):
        self.db.save_user_setting(user_id, key, value)

    @property
    def ollama_host(self) -> str:
        return self._settings.get("ollama_host", "http://localhost:11434")

    @property
    def theme(self) -> str:
        return self._settings.get("theme", "dark")

    @theme.setter
    def theme(self, value: str):
        self._settings["theme"] = value
        self.save_file_config()
