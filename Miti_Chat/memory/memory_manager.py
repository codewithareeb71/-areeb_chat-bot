import json
import logging
import re
from typing import List, Dict, Any, Optional
from datetime import datetime
from database.database import DatabaseManager

logger = logging.getLogger(__name__)


class MemoryManager:
    def __init__(self):
        self.db = DatabaseManager()

    def store_memory(
        self,
        user_id: int,
        key: str,
        content: str,
        context: str = "general",
        importance: float = 0.5,
    ) -> int:
        existing = self.db.fetch_one(
            "SELECT id FROM memory WHERE user_id = ? AND key = ?",
            (user_id, key),
        )

        if existing:
            self.db.update(
                """UPDATE memory SET content = ?, context = ?, importance = ?,
                   updated_at = ? WHERE id = ?""",
                (content, context, importance, datetime.now().isoformat(), existing["id"]),
            )
            return existing["id"]
        else:
            return self.db.insert(
                """INSERT INTO memory (user_id, key, content, context, importance)
                   VALUES (?, ?, ?, ?, ?)""",
                (user_id, key, content, context, importance),
            )

    def get_memories(
        self, user_id: int, context: Optional[str] = None, limit: int = 20
    ) -> List[Dict[str, Any]]:
        if context:
            return self.db.fetch_all(
                """SELECT * FROM memory WHERE user_id = ? AND context = ?
                   ORDER BY importance DESC, updated_at DESC LIMIT ?""",
                (user_id, context, limit),
            )
        return self.db.fetch_all(
            """SELECT * FROM memory WHERE user_id = ?
               ORDER BY importance DESC, updated_at DESC LIMIT ?""",
            (user_id, limit),
        )

    def get_relevant_memories(
        self, user_id: int, query: str, limit: int = 10
    ) -> List[Dict[str, Any]]:
        memories = self.get_memories(user_id, limit=50)
        query_lower = query.lower()
        query_words = set(query_lower.split())

        scored = []
        for mem in memories:
            score = 0.0
            content_lower = (mem.get("key", "") + " " + mem.get("content", "")).lower()

            for word in query_words:
                if word in content_lower:
                    score += 0.2
                    if content_lower.count(word) > 1:
                        score += 0.1

            if query_lower in content_lower:
                score += 0.5

            score *= mem.get("importance", 0.5)
            scored.append((score, mem))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [m for _, m in scored[:limit] if _ > 0]

    def extract_memories_from_conversation(
        self, user_id: int, user_message: str, ai_response: str
    ):
        facts = self._extract_facts(user_message)
        for fact in facts:
            self.store_memory(
                user_id=user_id,
                key=fact["key"],
                content=fact["content"],
                context="conversation",
                importance=fact.get("importance", 0.3),
            )

    def _extract_facts(self, text: str) -> List[Dict[str, Any]]:
        facts = []

        patterns = [
            (r"(?:my name is |I am |I'm |call me )(.+?)(?:\.|,|$)", "user_name", 0.8),
            (r"(?:I work as |I am a |my job is |I'm an? )(.+?)(?:\.|,|$)", "user_occupation", 0.6),
            (r"(?:I (?:live in|am from|am based in) )(.+?)(?:\.|,|$)", "user_location", 0.5),
            (r"(?:I like |I love |I enjoy |my hobby is )(.+?)(?:\.|,|$)", "user_interest", 0.4),
            (r"(?:I (?:use |work with |develop in |code in |program in) )(.+?)(?:\.|,|$)", "user_tech_stack", 0.5),
        ]

        for pattern, key_base, importance in patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                facts.append({
                    "key": key_base,
                    "content": match.strip(),
                    "importance": importance,
                })

        return facts

    def delete_memory(self, memory_id: int) -> bool:
        count = self.db.delete("DELETE FROM memory WHERE id = ?", (memory_id,))
        return count > 0

    def clear_user_memories(self, user_id: int):
        self.db.delete("DELETE FROM memory WHERE user_id = ?", (user_id,))

    def get_memory_count(self, user_id: int) -> int:
        row = self.db.fetch_one(
            "SELECT COUNT(*) as cnt FROM memory WHERE user_id = ?", (user_id,)
        )
        return row["cnt"] if row else 0
