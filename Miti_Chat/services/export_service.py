import os
import json
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional
from database.database import DatabaseManager

logger = logging.getLogger(__name__)

EXPORT_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "exports")
os.makedirs(EXPORT_DIR, exist_ok=True)


class ExportService:
    def __init__(self):
        self.db = DatabaseManager()

    def export_chat_text(self, chat_id: int, messages: List[Dict[str, Any]]) -> str:
        chat = self.db.fetch_one("SELECT title FROM chats WHERE id = ?", (chat_id,))
        title = chat["title"] if chat else "Chat Export"
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{title.replace(' ', '_')}_{timestamp}.txt"
        filepath = os.path.join(EXPORT_DIR, filename)

        lines = [
            f"{'='*60}",
            f"  Miti_Chat AI - Chat Export",
            f"  Title: {title}",
            f"  Exported: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"{'='*60}",
            "",
        ]

        for msg in messages:
            role = msg["role"].upper()
            content = msg["content"]
            timestamp = msg.get("created_at", "")
            lines.append(f"[{role}] {timestamp}")
            lines.append("-" * 40)
            lines.append(content)
            lines.append("")

        with open(filepath, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))

        logger.info(f"Exported chat {chat_id} to TXT: {filepath}")
        return filepath

    def export_chat_json(self, chat_id: int, messages: List[Dict[str, Any]]) -> str:
        chat = self.db.fetch_one("SELECT title FROM chats WHERE id = ?", (chat_id,))
        title = chat["title"] if chat else "Chat Export"
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{title.replace(' ', '_')}_{timestamp}.json"
        filepath = os.path.join(EXPORT_DIR, filename)

        export_data = {
            "chat_title": title,
            "export_date": datetime.now().isoformat(),
            "messages": [
                {
                    "role": m["role"],
                    "content": m["content"],
                    "timestamp": m.get("created_at", ""),
                }
                for m in messages
            ],
        }

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(export_data, f, indent=2, ensure_ascii=False)

        logger.info(f"Exported chat {chat_id} to JSON: {filepath}")
        return filepath

    def export_chat_markdown(self, chat_id: int, messages: List[Dict[str, Any]]) -> str:
        chat = self.db.fetch_one("SELECT title FROM chats WHERE id = ?", (chat_id,))
        title = chat["title"] if chat else "Chat Export"
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{title.replace(' ', '_')}_{timestamp}.md"
        filepath = os.path.join(EXPORT_DIR, filename)

        lines = [
            f"# {title}",
            f"",
            f"**Exported:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"",
            f"---",
            f"",
        ]

        for msg in messages:
            role = msg["role"].upper()
            content = msg["content"]
            lines.append(f"### {role}")
            lines.append(f"")
            lines.append(content)
            lines.append(f"")
            lines.append(f"---")
            lines.append(f"")

        with open(filepath, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))

        logger.info(f"Exported chat {chat_id} to Markdown: {filepath}")
        return filepath

    def get_export_formats(self) -> List[str]:
        return ["Text (.txt)", "Markdown (.md)", "JSON (.json)"]

    def list_exports(self) -> List[Dict[str, Any]]:
        exports = []
        if not os.path.exists(EXPORT_DIR):
            return exports
        for fname in os.listdir(EXPORT_DIR):
            fpath = os.path.join(EXPORT_DIR, fname)
            if os.path.isfile(fpath):
                exports.append(
                    {
                        "name": fname,
                        "path": fpath,
                        "size": os.path.getsize(fpath),
                        "modified": datetime.fromtimestamp(
                            os.path.getmtime(fpath)
                        ).isoformat(),
                    }
                )
        return sorted(exports, key=lambda x: x["modified"], reverse=True)
