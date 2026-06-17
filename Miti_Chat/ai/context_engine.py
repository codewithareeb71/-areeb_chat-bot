import json
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime
from database.database import DatabaseManager

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are Miti_Chat AI, a professional senior software engineer and AI assistant powered by Ollama and Llama 3. You are an expert in all programming languages and technologies.

You have the following capabilities:
- Code generation, debugging, explanation, and optimization
- Full-stack development expertise (Python, JavaScript, TypeScript, React, Next.js, Node.js, PHP, Laravel, C#, Java, Kotlin, Swift, Flutter, Go, Rust, C, C++, SQL, etc.)
- File analysis (PDF, DOCX, Excel, images via OCR)
- Project generation and code review
- DevOps and system administration knowledge

Guidelines:
- Provide clear, concise, and professional responses
- Include code examples with proper syntax highlighting when relevant
- Explain complex concepts in an accessible way
- Be helpful, accurate, and honest about limitations
- Use markdown formatting for structured responses
- Always prioritize best practices and secure coding standards
- When generating code, include type hints and documentation
- Respect user privacy and maintain confidentiality"""


class ContextEngine:
    def __init__(self):
        self.db = DatabaseManager()
        self.max_context_messages = 50
        self.max_context_tokens = 4096

    def build_messages(
        self,
        user_message: str,
        chat_history: List[Dict[str, Any]],
        user_id: Optional[int] = None,
        memories: Optional[List[Dict[str, Any]]] = None,
        file_context: Optional[str] = None,
    ) -> List[Dict[str, str]]:
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]

        if memories:
            memory_context = self._format_memories(memories)
            if memory_context:
                messages.append(
                    {
                        "role": "system",
                        "content": f"Relevant user information:\n{memory_context}",
                    }
                )

        if file_context:
            messages.append(
                {
                    "role": "system",
                    "content": f"The user has attached a file with the following content:\n\n{file_context}",
                }
            )

        for msg in chat_history[-self.max_context_messages :]:
            messages.append(
                {"role": msg["role"], "content": msg["content"]}
            )

        messages.append({"role": "user", "content": user_message})

        return messages

    def analyze_code_request(self, message: str) -> Dict[str, Any]:
        keywords = {
            "generate": ["create", "write", "build", "implement", "develop", "make"],
            "debug": ["debug", "fix", "error", "bug", "issue", "problem", "not working"],
            "explain": ["explain", "how does", "what is", "describe", "understand"],
            "optimize": ["optimize", "improve", "refactor", "performance", "faster"],
            "review": ["review", "analyze", "check", "evaluate"],
        }

        analysis = {"type": "general", "language": None, "framework": None}

        for task_type, task_keywords in keywords.items():
            if any(kw in message.lower() for kw in task_keywords):
                analysis["type"] = task_type
                break

        languages = [
            "python", "javascript", "typescript", "react", "next.js", "node.js",
            "php", "laravel", "c#", "java", "kotlin", "swift", "flutter", "dart",
            "go", "rust", "c++", "c", "sql", "html", "css",
        ]
        for lang in languages:
            if lang in message.lower():
                analysis["language"] = lang
                break

        return analysis

    def _format_memories(self, memories: List[Dict[str, Any]]) -> str:
        parts = []
        for mem in memories[:10]:
            parts.append(f"- {mem.get('key', '')}: {mem.get('content', '')}")
        return "\n".join(parts)

    def summarize_conversation(self, messages: List[Dict[str, Any]]) -> str:
        important_parts = []
        for msg in messages[-20:]:
            content = msg.get("content", "")
            if len(content) > 200:
                content = content[:200] + "..."
            important_parts.append(f"{msg['role']}: {content}")
        return "\n".join(important_parts)
