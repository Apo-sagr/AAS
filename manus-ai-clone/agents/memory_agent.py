# ============================================================
# agents/memory_agent.py — وكيل الذاكرة والتعلم
# ============================================================
"""
وكيل الذاكرة والتعلم (Learning & Memory Agent)
===============================================
يدمج مع Mem0 كطبقة ذاكرة طويلة الأمد:
1. حفظ الدروس المستفادة من المهام
2. حفظ تفضيلات المستخدم
3. استرجاع الذاكرة ذات الصلة عند بدء مهمة
4. تحديث الذاكرة بناءً على التغذية الراجعة
5. ذاكرة episodic (أحداث) و semantic (مفاهيم)
"""

from __future__ import annotations
import logging
import os
import json
from typing import List, Dict, Any, Optional
from datetime import datetime
from .base_agent import BaseAgent

logger = logging.getLogger(__name__)


class MemoryAgent(BaseAgent):
    """
    وكيل الذاكرة والتعلم
    --------------------
    يدعم ثلاث طبقات من الذاكرة:
    1. Memory Core (Mem0): ذاكرة دلالية طويلة الأمد
    2. Session Memory: ذاكرة الجلسة الحالية
    3. Knowledge Base: قاعدة المعرفة المحسّنة
    """

    def __init__(
        self,
        model_name: Optional[str] = None,
        base_url: Optional[str] = None,
        api_key: Optional[str] = None,
        temperature: float = 0.0,
        max_tokens: int = 4000,
        provider: str = "",
    ):
        super().__init__(model_name, base_url, api_key, temperature, max_tokens, provider)
        self.name = "MemoryAgent"
        self.description = "وكيل الذاكرة والتعلم — يحفظ ويسترجع المعرفة"
        self.mem0_client = None
        self._session_memory = []
        self._memory_store = None  # SQLite fallback

    def _init_mem0(self):
        """تهيئة Mem0"""
        if self.mem0_client is not None:
            return

        api_key = os.getenv("MEM0_API_KEY", "")
        if not api_key:
            logger.info("Mem0 غير مُهيّأ (MEM0_API_KEY غير موجود) — استخدام SQLite كبديل")
            self._init_sqlite_memory()
            return

        try:
            from mem0 import Memory
            self.mem0_client = Memory(
                llm={"provider": "openai", "config": {"model": "gpt-4o-mini"}},
                vector_store={"provider": "qdrant", "config": {"collection_name": "mem0_memories"}},
            )
            logger.info("✅ تم تهيئة Mem0")
        except ImportError:
            logger.warning("mem0 غير مثبت — استخدام SQLite كبديل")
            self._init_sqlite_memory()
        except Exception as e:
            logger.warning(f"فشل تهيئة Mem0 ({e}) — استخدام SQLite كبديل")
            self._init_sqlite_memory()

    def _init_sqlite_memory(self):
        """تهيئة ذاكرة SQLite كبديل"""
        try:
            import sqlite3

            db_path = os.getenv("MEMORY_DB_PATH", "./data/memory.db")
            os.makedirs(os.path.dirname(db_path), exist_ok=True)

            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS memories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id TEXT DEFAULT 'default',
                    content TEXT NOT NULL,
                    category TEXT DEFAULT 'general',
                    importance REAL DEFAULT 0.5,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    accessed_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    access_count INTEGER DEFAULT 0
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS lessons (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task TEXT,
                    lesson TEXT NOT NULL,
                    context TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.commit()
            conn.close()

            self._memory_store = db_path
            logger.info(f"✅ تم تهيئة ذاكرة SQLite: {db_path}")

        except Exception as e:
            logger.error(f"فشل تهيئة SQLite memory: {e}")

    def run(self, task: str, mode: str = "remember", context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        تشغيل وكيل الذاكرة.

        Args:
            task: محتوى الذاكرة أو الاستعلام
            mode: "remember" (حفظ)، "recall" (استرجاع)، "learn" (تعلم)، "forget" (حذف)
            context: سياق إضافي (user_id, category, etc.)

        Returns:
            نتيجة عملية الذاكرة
        """
        logger.info(f"🧠 عملية ذاكرة: {mode} — {task[:50]}...")

        result = {
            "agent": self.name,
            "mode": mode,
            "is_complete": False,
        }

        self._init_mem0()

        user_id = (context or {}).get("user_id", "default")
        category = (context or {}).get("category", "general")

        if mode == "remember":
            result["output"] = self._remember(task, user_id, category)
        elif mode == "recall":
            result["output"] = self._recall(task, user_id, category)
        elif mode == "learn":
            result["output"] = self._learn(task, user_id, context)
        elif mode == "forget":
            result["output"] = self._forget(task, user_id)
        elif mode == "summary":
            result["output"] = self._get_memory_summary(user_id)
        else:
            result["output"] = f"وضع غير معروف: {mode}"

        result["is_complete"] = True
        return result

    def _remember(self, content: str, user_id: str, category: str) -> str:
        """حفظ معلومة في الذاكرة"""
        # تسجيل في ذاكرة الجلسة
        self._session_memory.append({
            "content": content,
            "category": category,
            "timestamp": datetime.now().isoformat(),
        })

        # حفظ عبر Mem0
        if self.mem0_client:
            try:
                self.mem0_client.add(
                    messages=[{"role": "user", "content": content}],
                    user_id=user_id,
                    metadata={"category": category},
                )
                return f"✅ تم حفظ المعلومة في Mem0 ({user_id}/{category})"
            except Exception as e:
                logger.warning(f"فشل Mem0: {e}")

        # حفظ في SQLite
        if self._memory_store:
            try:
                import sqlite3
                conn = sqlite3.connect(self._memory_store)
                conn.execute(
                    "INSERT INTO memories (user_id, content, category) VALUES (?, ?, ?)",
                    (user_id, content, category),
                )
                conn.commit()
                conn.close()
                return f"✅ تم حفظ المعلومة في الذاكرة ({user_id}/{category})"
            except Exception as e:
                return f"❌ فشل الحفظ: {e}"

        return "❌ لا توجد طريقة لحفظ الذاكرة"

    def _recall(self, query: str, user_id: str, category: str) -> str:
        """استرجاع معلومات ذات صلة من الذاكرة"""
        memories = []

        # بحث في Mem0
        if self.mem0_client:
            try:
                results = self.mem0_client.search(
                    query=query,
                    user_id=user_id,
                    limit=10,
                )
                for r in results:
                    memories.append({
                        "content": r.get("memory", ""),
                        "score": r.get("score", 0),
                        "category": r.get("metadata", {}).get("category", ""),
                    })
            except Exception as e:
                logger.warning(f"فشل بحث Mem0: {e}")

        # بحث في SQLite
        if self._memory_store and not memories:
            try:
                import sqlite3
                conn = sqlite3.connect(self._memory_store)
                cursor = conn.cursor()

                # بحث تقريبي
                cursor.execute(
                    "SELECT content, category, importance FROM memories "
                    "WHERE user_id = ? AND content LIKE ? "
                    "ORDER BY importance DESC LIMIT 10",
                    (user_id, f"%{query}%"),
                )
                for row in cursor.fetchall():
                    memories.append({
                        "content": row[0],
                        "score": row[2] or 0.5,
                        "category": row[1],
                    })
                conn.close()
            except Exception as e:
                logger.warning(f"فشل بحث SQLite: {e}")

        if not memories:
            return f"📭 لا توجد ذكريات ذات صلة بـ: '{query}'"

        # تنسيق النتائج
        lines = [f"🧠 ذكريات ذات صلة بـ '{query}':\n"]
        for i, m in enumerate(memories[:10], 1):
            lines.append(f"{i}. [{m.get('category', '')} | صلة: {m.get('score', 0):.2f}]")
            lines.append(f"   {m['content']}")

        return "\n".join(lines)

    def _learn(self, content: str, user_id: str, context: Optional[Dict[str, Any]]) -> str:
        """تعلم درس جديد من تجربة"""
        task = (context or {}).get("task", "")
        lesson_text = content

        # حفظ الدرس
        if self._memory_store:
            try:
                import sqlite3
                conn = sqlite3.connect(self._memory_store)
                conn.execute(
                    "INSERT INTO lessons (task, lesson, context) VALUES (?, ?, ?)",
                    (task, lesson_text, json.dumps(context or {})),
                )
                conn.commit()
                conn.close()
                return f"✅ تم حفظ الدرس: {lesson_text[:50]}..."
            except Exception as e:
                return f"❌ فشل حفظ الدرس: {e}"

        return "❌ لا توجد ذاكرة لحفظ الدروس"

    def _forget(self, query: str, user_id: str) -> str:
        """حذف معلومات من الذاكرة"""
        if self._memory_store:
            try:
                import sqlite3
                conn = sqlite3.connect(self._memory_store)
                cursor = conn.execute(
                    "DELETE FROM memories WHERE user_id = ? AND content LIKE ?",
                    (user_id, f"%{query}%"),
                )
                deleted = cursor.rowcount
                conn.commit()
                conn.close()
                return f"✅ تم حذف {deleted} سجل"
            except Exception as e:
                return f"❌ فشل الحذف: {e}"

        if self.mem0_client:
            try:
                results = self.mem0_client.search(query=query, user_id=user_id)
                for r in results:
                    self.mem0_client.delete(memory_id=r.get("id", ""), user_id=user_id)
                return f"✅ تم حذف الذكريات ذات الصلة"
            except Exception as e:
                return f"❌ فشل الحذف: {e}"

        return "❌ لا توجد ذاكرة للحذف"

    def _get_memory_summary(self, user_id: str) -> str:
        """ملخص الذاكرة"""
        lines = [f"📋 ملخص الذاكرة ({user_id}):\n"]

        lines.append(f"  ذكريات الجلسة: {len(self._session_memory)}")

        if self._memory_store:
            try:
                import sqlite3
                conn = sqlite3.connect(self._memory_store)
                cursor = conn.cursor()

                cursor.execute("SELECT COUNT(*) FROM memories WHERE user_id = ?", (user_id,))
                count = cursor.fetchone()[0]
                lines.append(f"  ذكريات محفوظة: {count}")

                cursor.execute("SELECT COUNT(*) FROM lessons")
                lessons_count = cursor.fetchone()[0]
                lines.append(f"  دروس مستفادة: {lessons_count}")

                conn.close()
            except Exception:
                pass

        if self.mem0_client:
            lines.append("  Mem0: مُهيّأ")

        return "\n".join(lines)

    def get_relevant_memory(self, task: str, user_id: str = "default") -> str:
        """الحصول على ذاكرة ذات صلة بمهمة (للوكلاء الأخرين)"""
        return self._recall(task, user_id, "general")
