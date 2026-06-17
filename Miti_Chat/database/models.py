import sqlite3
import os
from typing import Optional, List, Dict, Any
from datetime import datetime
import json


class User:
    def __init__(self, row: Optional[Dict[str, Any]] = None):
        self.id: int = 0
        self.username: str = ""
        self.email: str = ""
        self.password_hash: str = ""
        self.is_active: bool = True
        self.is_verified: bool = False
        self.verification_token: Optional[str] = None
        self.reset_token: Optional[str] = None
        self.reset_token_expires: Optional[str] = None
        self.last_login: Optional[str] = None
        self.created_at: str = ""
        self.updated_at: str = ""
        if row:
            self._from_dict(row)

    def _from_dict(self, row: Dict[str, Any]):
        for key, value in row.items():
            if hasattr(self, key):
                if key in ("is_active", "is_verified"):
                    setattr(self, key, bool(value))
                else:
                    setattr(self, key, value)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "username": self.username,
            "email": self.email,
            "is_active": self.is_active,
            "is_verified": self.is_verified,
            "last_login": self.last_login,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }


class UserProfile:
    def __init__(self, row: Optional[Dict[str, Any]] = None):
        self.id: int = 0
        self.user_id: int = 0
        self.display_name: str = ""
        self.bio: str = ""
        self.location: str = ""
        self.avatar_path: Optional[str] = None
        self.theme_preference: str = "dark"
        self.created_at: str = ""
        self.updated_at: str = ""
        if row:
            self._from_dict(row)

    def _from_dict(self, row: Dict[str, Any]):
        for key, value in row.items():
            if hasattr(self, key):
                setattr(self, key, value)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "display_name": self.display_name,
            "bio": self.bio,
            "location": self.location,
            "avatar_path": self.avatar_path,
            "theme_preference": self.theme_preference,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }


class Chat:
    def __init__(self, row: Optional[Dict[str, Any]] = None):
        self.id: int = 0
        self.user_id: int = 0
        self.title: str = "New Chat"
        self.model: str = "llama3"
        self.category: str = "general"
        self.is_pinned: bool = False
        self.is_archived: bool = False
        self.created_at: str = ""
        self.updated_at: str = ""
        if row:
            self._from_dict(row)

    def _from_dict(self, row: Dict[str, Any]):
        for key, value in row.items():
            if hasattr(self, key):
                if key in ("is_pinned", "is_archived"):
                    setattr(self, key, bool(value))
                else:
                    setattr(self, key, value)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "title": self.title,
            "model": self.model,
            "category": self.category,
            "is_pinned": self.is_pinned,
            "is_archived": self.is_archived,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }


class Message:
    def __init__(self, row: Optional[Dict[str, Any]] = None):
        self.id: int = 0
        self.chat_id: int = 0
        self.role: str = ""  # user, assistant, system
        self.content: str = ""
        self.metadata: Optional[str] = None
        self.created_at: str = ""
        if row:
            self._from_dict(row)

    def _from_dict(self, row: Dict[str, Any]):
        for key, value in row.items():
            if hasattr(self, key):
                setattr(self, key, value)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "chat_id": self.chat_id,
            "role": self.role,
            "content": self.content,
            "metadata": self.metadata,
            "created_at": self.created_at,
        }


class Setting:
    def __init__(self, row: Optional[Dict[str, Any]] = None):
        self.id: int = 0
        self.user_id: int = 0
        self.key: str = ""
        self.value: str = ""
        if row:
            self._from_dict(row)

    def _from_dict(self, row: Dict[str, Any]):
        for key, value in row.items():
            if hasattr(self, key):
                setattr(self, key, value)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "key": self.key,
            "value": self.value,
        }


class Memory:
    def __init__(self, row: Optional[Dict[str, Any]] = None):
        self.id: int = 0
        self.user_id: int = 0
        self.key: str = ""
        self.content: str = ""
        self.context: str = "general"
        self.importance: float = 0.5
        self.created_at: str = ""
        self.updated_at: str = ""
        if row:
            self._from_dict(row)

    def _from_dict(self, row: Dict[str, Any]):
        for key, value in row.items():
            if hasattr(self, key):
                setattr(self, key, value)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "key": self.key,
            "content": self.content,
            "context": self.context,
            "importance": self.importance,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }


class FileRecord:
    def __init__(self, row: Optional[Dict[str, Any]] = None):
        self.id: int = 0
        self.user_id: int = 0
        self.chat_id: Optional[int] = None
        self.filename: str = ""
        self.filepath: str = ""
        self.filetype: str = ""
        self.filesize: int = 0
        self.content_text: Optional[str] = None
        self.created_at: str = ""
        if row:
            self._from_dict(row)

    def _from_dict(self, row: Dict[str, Any]):
        for key, value in row.items():
            if hasattr(self, key):
                setattr(self, key, value)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "chat_id": self.chat_id,
            "filename": self.filename,
            "filepath": self.filepath,
            "filetype": self.filetype,
            "filesize": self.filesize,
            "content_text": self.content_text,
            "created_at": self.created_at,
        }


class AIModel:
    def __init__(self, row: Optional[Dict[str, Any]] = None):
        self.id: int = 0
        self.name: str = ""
        self.display_name: str = ""
        self.provider: str = "ollama"
        self.is_available: bool = True
        self.is_default: bool = False
        self.parameters: Optional[str] = None
        self.created_at: str = ""
        if row:
            self._from_dict(row)

    def _from_dict(self, row: Dict[str, Any]):
        for key, value in row.items():
            if hasattr(self, key):
                if key in ("is_available", "is_default"):
                    setattr(self, key, bool(value))
                else:
                    setattr(self, key, value)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "display_name": self.display_name,
            "provider": self.provider,
            "is_available": self.is_available,
            "is_default": self.is_default,
            "parameters": self.parameters,
            "created_at": self.created_at,
        }
