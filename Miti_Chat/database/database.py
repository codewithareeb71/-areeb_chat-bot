import sqlite3
import os
import shutil
import json
import logging
import hashlib
from datetime import datetime
from typing import Optional, List, Dict, Any, Tuple
from contextlib import contextmanager

logger = logging.getLogger(__name__)

DB_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "database")
DB_PATH = os.path.join(DB_DIR, "miti_chat.db")
BACKUP_DIR = os.path.join(DB_DIR, "backups")
MIGRATIONS_DIR = os.path.join(DB_DIR, "migrations")

os.makedirs(BACKUP_DIR, exist_ok=True)
os.makedirs(MIGRATIONS_DIR, exist_ok=True)

SCHEMA_VERSION = 1


class DatabaseManager:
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
        self._conn: Optional[sqlite3.Connection] = None

    def connect(self) -> sqlite3.Connection:
        if self._conn is None:
            self._conn = sqlite3.connect(DB_PATH, check_same_thread=False)
            self._conn.row_factory = sqlite3.Row
            self._conn.execute("PRAGMA journal_mode=WAL")
            self._conn.execute("PRAGMA foreign_keys=ON")
        return self._conn

    @contextmanager
    def get_connection(self):
        conn = self.connect()
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            logger.error(f"Database error: {e}")
            raise

    def execute(self, query: str, params: tuple = ()) -> sqlite3.Cursor:
        with self.get_connection() as conn:
            return conn.execute(query, params)

    def executemany(self, query: str, params: List[tuple]) -> sqlite3.Cursor:
        with self.get_connection() as conn:
            return conn.executemany(query, params)

    def fetch_one(self, query: str, params: tuple = ()) -> Optional[Dict[str, Any]]:
        with self.get_connection() as conn:
            row = conn.execute(query, params).fetchone()
            if row:
                return dict(row)
            return None

    def fetch_all(self, query: str, params: tuple = ()) -> List[Dict[str, Any]]:
        with self.get_connection() as conn:
            rows = conn.execute(query, params).fetchall()
            return [dict(row) for row in rows]

    def insert(self, query: str, params: tuple = ()) -> int:
        with self.get_connection() as conn:
            cursor = conn.execute(query, params)
            return cursor.lastrowid

    def update(self, query: str, params: tuple = ()) -> int:
        with self.get_connection() as conn:
            cursor = conn.execute(query, params)
            return cursor.rowcount

    def delete(self, query: str, params: tuple = ()) -> int:
        with self.get_connection() as conn:
            cursor = conn.execute(query, params)
            return cursor.rowcount


def init_database():
    db = DatabaseManager()
    conn = db.connect()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS schema_version (
            version INTEGER PRIMARY KEY,
            applied_at TEXT NOT NULL
        )
    """)

    row = cursor.execute(
        "SELECT version FROM schema_version ORDER BY version DESC LIMIT 1"
    ).fetchone()
    current_version = row[0] if row else 0

    if current_version < 1:
        _apply_v1(cursor)
        cursor.execute(
            "INSERT INTO schema_version (version, applied_at) VALUES (?, ?)",
            (1, datetime.now().isoformat()),
        )
        logger.info("Applied schema version 1")

    conn.commit()
    _seed_default_data(db)
    logger.info("Database initialized successfully")


def _apply_v1(cursor: sqlite3.Cursor):
    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            is_active INTEGER DEFAULT 1,
            is_verified INTEGER DEFAULT 0,
            verification_token TEXT,
            reset_token TEXT,
            reset_token_expires TEXT,
            last_login TEXT,
            created_at TEXT DEFAULT (datetime('now')),
            updated_at TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS user_profiles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL UNIQUE,
            display_name TEXT DEFAULT '',
            bio TEXT DEFAULT '',
            location TEXT DEFAULT '',
            avatar_path TEXT,
            theme_preference TEXT DEFAULT 'dark',
            created_at TEXT DEFAULT (datetime('now')),
            updated_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS chats (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT DEFAULT 'New Chat',
            model TEXT DEFAULT 'llama3',
            category TEXT DEFAULT 'general',
            is_pinned INTEGER DEFAULT 0,
            is_archived INTEGER DEFAULT 0,
            created_at TEXT DEFAULT (datetime('now')),
            updated_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            chat_id INTEGER NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            metadata TEXT,
            created_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (chat_id) REFERENCES chats(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS settings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            key TEXT NOT NULL,
            value TEXT NOT NULL,
            UNIQUE(user_id, key),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS memory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            key TEXT NOT NULL,
            content TEXT NOT NULL,
            context TEXT DEFAULT 'general',
            importance REAL DEFAULT 0.5,
            created_at TEXT DEFAULT (datetime('now')),
            updated_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS files (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            chat_id INTEGER,
            filename TEXT NOT NULL,
            filepath TEXT NOT NULL,
            filetype TEXT NOT NULL,
            filesize INTEGER DEFAULT 0,
            content_text TEXT,
            created_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (chat_id) REFERENCES chats(id) ON DELETE SET NULL
        );

        CREATE TABLE IF NOT EXISTS ai_models (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            display_name TEXT NOT NULL,
            provider TEXT DEFAULT 'ollama',
            is_available INTEGER DEFAULT 1,
            is_default INTEGER DEFAULT 0,
            parameters TEXT,
            created_at TEXT DEFAULT (datetime('now'))
        );

        CREATE INDEX IF NOT EXISTS idx_chats_user ON chats(user_id);
        CREATE INDEX IF NOT EXISTS idx_chats_pinned ON chats(is_pinned);
        CREATE INDEX IF NOT EXISTS idx_messages_chat ON messages(chat_id);
        CREATE INDEX IF NOT EXISTS idx_memory_user ON memory(user_id);
        CREATE INDEX IF NOT EXISTS idx_files_user ON files(user_id);
        CREATE INDEX IF NOT EXISTS idx_files_chat ON files(chat_id);
        CREATE INDEX IF NOT EXISTS idx_settings_user ON settings(user_id);
    """)


def _seed_default_data(db: DatabaseManager):
    existing = db.fetch_one("SELECT COUNT(*) as cnt FROM ai_models")
    if existing and existing["cnt"] > 0:
        return

    default_models = [
        ("llama3", "Llama 3", "ollama", 1, 1, json.dumps({"temperature": 0.7, "top_p": 0.9})),
        ("llama3:8b", "Llama 3 8B", "ollama", 1, 0, json.dumps({"temperature": 0.7, "top_p": 0.9})),
        ("llama3:70b", "Llama 3 70B", "ollama", 1, 0, json.dumps({"temperature": 0.7, "top_p": 0.9})),
        ("llama2", "Llama 2", "ollama", 1, 0, json.dumps({"temperature": 0.7, "top_p": 0.9})),
        ("mistral", "Mistral", "ollama", 1, 0, json.dumps({"temperature": 0.7, "top_p": 0.9})),
        ("codellama", "Code Llama", "ollama", 1, 0, json.dumps({"temperature": 0.6, "top_p": 0.9})),
        ("mixtral", "Mixtral 8x7B", "ollama", 1, 0, json.dumps({"temperature": 0.7, "top_p": 0.9})),
        ("phi", "Phi-3", "ollama", 1, 0, json.dumps({"temperature": 0.7, "top_p": 0.9})),
        ("neural-chat", "Neural Chat", "ollama", 1, 0, json.dumps({"temperature": 0.7, "top_p": 0.9})),
        ("starling-lm", "Starling LM", "ollama", 1, 0, json.dumps({"temperature": 0.7, "top_p": 0.9})),
    ]

    for model in default_models:
        db.execute(
            """INSERT INTO ai_models (name, display_name, provider, is_available, is_default, parameters)
               VALUES (?, ?, ?, ?, ?, ?)""",
            model,
        )


def backup_database() -> str:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = os.path.join(BACKUP_DIR, f"miti_chat_backup_{timestamp}.db")
    shutil.copy2(DB_PATH, backup_path)
    logger.info(f"Database backed up to {backup_path}")
    return backup_path


def restore_database(backup_path: str) -> bool:
    if not os.path.exists(backup_path):
        logger.error(f"Backup file not found: {backup_path}")
        return False
    try:
        if os.path.exists(DB_PATH):
            os.rename(
                DB_PATH,
                DB_PATH + f".corrupted_{datetime.now().strftime('%Y%m%d%H%M%S')}",
            )
        shutil.copy2(backup_path, DB_PATH)
        logger.info(f"Database restored from {backup_path}")
        return True
    except Exception as e:
        logger.error(f"Failed to restore database: {e}")
        return False


def verify_database() -> bool:
    try:
        db = DatabaseManager()
        conn = db.connect()
        cursor = conn.cursor()
        cursor.execute("SELECT count(*) FROM sqlite_master WHERE type='table'")
        table_count = cursor.fetchone()[0]
        required_tables = {
            "users", "user_profiles", "chats", "messages",
            "settings", "memory", "files", "ai_models", "schema_version",
        }
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        existing_tables = {row[0] for row in cursor.fetchall()}
        return required_tables.issubset(existing_tables)
    except Exception as e:
        logger.error(f"Database verification failed: {e}")
        return False


def get_db_stats() -> Dict[str, Any]:
    db = DatabaseManager()
    stats = {}
    tables = ["users", "chats", "messages", "files", "memory"]
    for table in tables:
        row = db.fetch_one(f"SELECT COUNT(*) as cnt FROM {table}")
        stats[table] = row["cnt"] if row else 0
    stats["database_size"] = os.path.getsize(DB_PATH) if os.path.exists(DB_PATH) else 0
    return stats
