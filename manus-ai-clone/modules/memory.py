"""
Memory System — نظام الذاكرة
============================
يجمع بين Zep للذاكرة طويلة المدى و LangGraph Memory
للذاكرة قصيرة المدى أثناء الجلسة.
"""

from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime
from typing import Any, Dict, List, Optional


class ShortTermMemory:
    """
    الذاكرة قصيرة المدى
    -------------------
    تتبع حالة الجلسة الحالية أثناء التشغيل.
    مخزنة في الذاكرة (RAM) أو SQLite.
    """

    def __init__(self, session_id: str, db_path: str = ":memory:"):
        self.session_id = session_id
        self.messages: List[Dict[str, str]] = []
        self.context: Dict[str, Any] = {}
        self._db_path = db_path
        self._init_db()

    def _init_db(self):
        """تهيئة قاعدة بيانات SQLite للجلسة"""
        if self._db_path == ":memory:":
            self.conn = sqlite3.connect(":memory:", check_same_thread=False)
        else:
            os.makedirs(os.path.dirname(self._db_path) or ".", exist_ok=True)
            self.conn = sqlite3.connect(self._db_path, check_same_thread=False)

        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT,
                role TEXT,
                content TEXT,
                timestamp TEXT
            )
        """)
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS context (
                key TEXT PRIMARY KEY,
                session_id TEXT,
                value TEXT
            )
        """)
        self.conn.commit()

    def add_message(self, role: str, content: str) -> None:
        """إضافة رسالة للذاكرة"""
        msg = {"role": role, "content": content, "timestamp": datetime.now().isoformat()}
        self.messages.append(msg)
        self.conn.execute(
            "INSERT INTO messages (session_id, role, content, timestamp) VALUES (?, ?, ?, ?)",
            (self.session_id, role, content, msg["timestamp"]),
        )
        self.conn.commit()

    def get_messages(self, limit: int = 50) -> List[Dict[str, str]]:
        """الحصول على آخر N رسالة"""
        return self.messages[-limit:]

    def set_context(self, key: str, value: Any) -> None:
        """تعيين قيمة في السياق"""
        self.context[key] = value
        self.conn.execute(
            "INSERT OR REPLACE INTO context (key, session_id, value) VALUES (?, ?, ?)",
            (key, self.session_id, json.dumps(value, ensure_ascii=False)),
        )
        self.conn.commit()

    def get_context(self, key: str, default: Any = None) -> Any:
        """الحصول على قيمة من السياق"""
        if key in self.context:
            return self.context[key]
        cursor = self.conn.execute(
            "SELECT value FROM context WHERE key = ? AND session_id = ?",
            (key, self.session_id),
        )
        row = cursor.fetchone()
        if row:
            value = json.loads(row[0])
            self.context[key] = value
            return value
        return default

    def clear(self) -> None:
        """مسح الذاكرة قصيرة المدى"""
        self.messages.clear()
        self.context.clear()
        self.conn.execute("DELETE FROM messages WHERE session_id = ?", (self.session_id,))
        self.conn.execute("DELETE FROM context WHERE session_id = ?", (self.session_id,))
        self.conn.commit()

    def close(self) -> None:
        """إغلاق الاتصال"""
        self.conn.close()


class LongTermMemory:
    """
    الذاكرة طويلة المدى
    -------------------
    تستخدم Zep لتخزين المعرفة والتجارب عبر الجلسات.
    بديل: SQLite محلي إذا Zep غير متاح.
    """

    def __init__(self, use_zep: bool = True, zep_url: str = ""):
        self.use_zep = use_zep
        self.zep_url = zep_url or os.getenv("ZEP_API_URL", "http://localhost:8000")
        self.zep = None

        if use_zep:
            try:
                from zep_python import Zep
                api_key = os.getenv("ZEP_API_KEY", "")
                self.zep = Zep(base_url=self.zep_url, api_key=api_key)
            except Exception:
                self.use_zep = False

        if not self.use_zep:
            # بديل SQLite
            self._db_path = os.path.join(
                os.getenv("DATA_DIR", "./data"), "long_term_memory.db"
            )
            os.makedirs(os.path.dirname(self._db_path) or ".", exist_ok=True)
            self.conn = sqlite3.connect(self._db_path, check_same_thread=False)
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS memories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT,
                    content TEXT,
                    metadata TEXT,
                    timestamp TEXT
                )
            """)
            self.conn.commit()

    def save_memory(self, session_id: str, content: str, metadata: Optional[Dict] = None) -> None:
        """حفظ ذكرى من جلسة"""
        if self.use_zep and self.zep:
            try:
                from zep_python.types import Message
                self.zep.memory.add(
                    session_id,
                    Message(
                        role="assistant",
                        content=content,
                        metadata=metadata or {},
                    ),
                )
            except Exception:
                pass
        else:
            self.conn.execute(
                "INSERT INTO memories (session_id, content, metadata, timestamp) VALUES (?, ?, ?, ?)",
                (session_id, content, json.dumps(metadata or {}), datetime.now().isoformat()),
            )
            self.conn.commit()

    def search_memories(self, query: str, session_id: str, limit: int = 5) -> List[Dict]:
        """البحث في الذكريات"""
        if self.use_zep and self.zep:
            try:
                results = self.zep.memory.search(
                    session_id=session_id,
                    text=query,
                    limit=limit,
                )
                return [
                    {"content": r.message.content, "metadata": r.message.metadata}
                    for r in results
                ]
            except Exception:
                return []
        else:
            cursor = self.conn.execute(
                "SELECT content, metadata FROM memories WHERE session_id = ? AND content LIKE ? ORDER BY id DESC LIMIT ?",
                (session_id, f"%{query}%", limit),
            )
            return [
                {"content": row[0], "metadata": json.loads(row[1])}
                for row in cursor.fetchall()
            ]

    def close(self) -> None:
        if not self.use_zep:
            self.conn.close()


class MemoryManager:
    """
    مدير الذاكرة
    -------------
    يجمع بين الذاكرة قصيرة وطويلة المدى.
    """

    def __init__(self, use_zep: bool = True):
        self.long_term = LongTermMemory(use_zep=use_zep)
        self.sessions: Dict[str, ShortTermMemory] = {}

    def get_session(self, session_id: str) -> ShortTermMemory:
        """الحصول على أو إنشاء ذاكرة جلسة"""
        if session_id not in self.sessions:
            self.sessions[session_id] = ShortTermMemory(session_id)
        return self.sessions[session_id]

    def save_session_memory(self, session_id: str, content: str, metadata: Optional[Dict] = None) -> None:
        """حفظ ذكرى من جلسة في الذاكرة طويلة المدى"""
        self.long_term.save_memory(session_id, content, metadata)

    def search_past_sessions(self, query: str, session_id: str, limit: int = 5) -> List[Dict]:
        """البحث في ذكريات جلسات سابقة"""
        return self.long_term.search_memories(query, session_id, limit)

    def close(self) -> None:
        for session in self.sessions.values():
            session.close()
        self.long_term.close()
