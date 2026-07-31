# ============================================================
# modules/agent_memory.py — إدارة ذاكرة الوكلاء المحسّنة (Mem0)
# ============================================================
"""
إدارة ذاكرة الوكلاء المتقدمة:
- تكامل مع Mem0 للذاكرة طويلة الأمد
- تخزين واسترجاع الذكريات الدلالية
- تلخيص وتجميع الذكريات تلقائيًا
- دعم جلسات متعددة لكل مستخدم
- بحث دلالي في الذكريات

المصدر المفتوح: Mem0
الرخصة: Apache 2.0
الرابط: https://github.com/mem0ai/mem0

المزايا على MemoryManager الأساسي:
- ذاكرة دلالية (ليست مجرد نص)
- استرجاع ذكي بالمعنى لا بالكلمات
- تلخيص تلقائي للذكريات المتكررة
- دعم قاعدة بيانات متجهة للبحث السريع
"""

import logging
import os
from typing import Optional, List, Dict, Any
from datetime import datetime

logger = logging.getLogger(__name__)


class AgentMemory:
    """
    نظام ذاكرة الوكلاء المحسّن عبر Mem0.
    """

    def __init__(
        self,
        user_id: str = "default",
        agent_id: str = "default",
        use_mem0: bool = True,
    ):
        """
        تهيئة نظام الذاكرة.

        Args:
            user_id: معرّف المستخدم
            agent_id: معرّف الوكيل
            use_mem0: استخدام Mem0 (False = تخزين محلي بسيط)
        """
        self.user_id = user_id
        self.agent_id = agent_id
        self.use_mem0 = use_mem0
        self._mem0_client = None
        self._local_memories: List[Dict] = []
        self._init_client()

    def _init_client(self):
        """تهيئة عميل Mem0."""
        if not self.use_mem0:
            return

        try:
            from mem0 import Memory
            config = {
                "vector_store": {
                    "provider": "chroma",
                    "config": {
                        "collection_name": "agent_memory",
                        "path": os.getenv("MEMORY_DB_PATH", "./data/memory.db").replace(".db", "_chroma"),
                    },
                },
                "llm": {
                    "provider": "openai",
                    "config": {
                        "openai_base_url": os.getenv("LM_STUDIO_URL", "http://localhost:1234/v1"),
                        "model": os.getenv("LM_STUDIO_MODEL", "local-model"),
                        "api_key": os.getenv("LM_STUDIO_API_KEY", "lm-studio"),
                    },
                },
            }
            self._mem0_client = Memory.from_config(config)
            logger.info("Mem0 client initialized successfully")
        except ImportError:
            logger.warning("mem0ai not installed, using local memory fallback")
            self.use_mem0 = False
        except Exception as e:
            logger.warning(f"Mem0 init failed: {e}, using local fallback")
            self.use_mem0 = False

    def add_memory(self, content: str, metadata: Optional[Dict] = None) -> str:
        """
        إضافة ذكرى جديدة.

        Args:
            content: محتوى الذكرى
            metadata: بيانات وصفية إضافية

        Returns:
            معرّف الذكرى
        """
        metadata = metadata or {}
        metadata.update({
            "agent_id": self.agent_id,
            "timestamp": datetime.utcnow().isoformat(),
        })

        if self.use_mem0 and self._mem0_client:
            try:
                result = self._mem0_client.add(
                    messages=content,
                    user_id=self.user_id,
                    metadata=metadata,
                )
                # Mem0 يعيد قائمة بالذكريات المُنشأة
                if isinstance(result, dict) and "results" in result:
                    memories = result["results"]
                    if memories:
                        return memories[0].get("id", "mem0_created")
                return "mem0_added"
            except Exception as e:
                logger.error(f"Mem0 add failed: {e}")
                # الانتقال للتخزين المحلي

        # تخزين محلي بسيط
        memory_id = f"local_{len(self._local_memories)}"
        self._local_memories.append({
            "id": memory_id,
            "content": content,
            "metadata": metadata,
        })
        return memory_id

    def search_memories(
        self,
        query: str,
        limit: int = 5,
    ) -> List[Dict[str, Any]]:
        """
        البحث الدلالي في الذكريات.

        Args:
            query: نص البحث
            limit: الحد الأقصى للنتائج

        Returns:
            قائمة بالذكريات المطابقة
        """
        if self.use_mem0 and self._mem0_client:
            try:
                results = self._mem0_client.search(
                    query=query,
                    user_id=self.user_id,
                    limit=limit,
                )
                if isinstance(results, list):
                    return [
                        {
                            "id": m.get("id", ""),
                            "content": m.get("memory", ""),
                            "score": m.get("score", 0),
                            "metadata": m.get("metadata", {}),
                        }
                        for m in results
                    ]
                return []
            except Exception as e:
                logger.error(f"Mem0 search failed: {e}")

        # بحث محلي بسيط (نصي)
        query_lower = query.lower()
        scored = []
        for mem in self._local_memories:
            content = mem["content"].lower()
            # تطابق بسيط بالكلمات
            query_words = set(query_lower.split())
            content_words = set(content.split())
            overlap = len(query_words & content_words)
            score = overlap / max(len(query_words), 1) if query_words else 0
            if score > 0:
                scored.append({
                    "id": mem["id"],
                    "content": mem["content"],
                    "score": score,
                    "metadata": mem["metadata"],
                })

        scored.sort(key=lambda x: x["score"], reverse=True)
        return scored[:limit]

    def get_all_memories(self, limit: int = 100) -> List[Dict[str, Any]]:
        """
        جلب جميع الذكريات.

        Args:
            limit: الحد الأقصى

        Returns:
            قائمة بكل الذكريات
        """
        if self.use_mem0 and self._mem0_client:
            try:
                results = self._mem0_client.get_all(user_id=self.user_id)
                if isinstance(results, dict) and "results" in results:
                    return [
                        {
                            "id": m.get("id", ""),
                            "content": m.get("memory", ""),
                            "metadata": m.get("metadata", {}),
                        }
                        for m in results["results"][:limit]
                    ]
                elif isinstance(results, list):
                    return [
                        {
                            "id": m.get("id", ""),
                            "content": m.get("memory", ""),
                            "metadata": m.get("metadata", {}),
                        }
                        for m in results[:limit]
                    ]
            except Exception as e:
                logger.error(f"Mem0 get_all failed: {e}")

        return [
            {
                "id": m["id"],
                "content": m["content"],
                "metadata": m["metadata"],
            }
            for m in self._local_memories[:limit]
        ]

    def delete_memory(self, memory_id: str) -> bool:
        """
        حذف ذكرى.

        Args:
            memory_id: معرّف الذكرى

        Returns:
            True إذا نجح الحذف
        """
        if self.use_mem0 and self._mem0_client:
            try:
                self._mem0_client.delete(memory_id)
                return True
            except Exception as e:
                logger.error(f"Mem0 delete failed: {e}")

        # حذف محلي
        self._local_memories = [m for m in self._local_memories if m["id"] != memory_id]
        return True

    def get_memory_summary(self) -> str:
        """
        توليد ملخص لكل الذكريات (مفيد للسياق).

        Returns:
            ملخص نصي للذكريات
        """
        memories = self.get_all_memories(limit=50)
        if not memories:
            return "لا توجد ذكريات مخزّنة."

        lines = [f"🧠 ملخص الذاكرة ({len(memories)} ذكرى):\n"]
        for mem in memories:
            content = mem["content"]
            # اقتطاع الذكريات الطويلة
            if len(content) > 200:
                content = content[:200] + "..."
            lines.append(f"  • {content}")

        return "\n".join(lines)

    def clear_all_memories(self) -> int:
        """
        مسح جميع الذكريات.

        Returns:
            عدد الذكريات الممسوحة
        """
        count = len(self.get_all_memories())

        if self.use_mem0 and self._mem0_client:
            try:
                # Mem0 لا يدعم مسح الكل مباشرة، نحذف واحدة تلو الأخرى
                for mem in self.get_all_memories():
                    self._mem0_client.delete(mem["id"])
            except Exception as e:
                logger.error(f"Mem0 clear failed: {e}")

        cleared = len(self._local_memories)
        self._local_memories = []
        return count + cleared


# نسخة افتراضية
_default_memory: Optional[AgentMemory] = None


def get_agent_memory(user_id: str = "default", agent_id: str = "default") -> AgentMemory:
    """الحصول على نسخة افتراضية من نظام الذاكرة."""
    global _default_memory
    if _default_memory is None:
        _default_memory = AgentMemory(user_id=user_id, agent_id=agent_id)
    return _default_memory


__all__ = [
    "AgentMemory",
    "get_agent_memory",
]
