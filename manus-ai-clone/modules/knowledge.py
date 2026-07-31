# ============================================================
# modules/knowledge.py — وحدة المعرفة (Knowledge Module)
# تستخدم ChromaDB لـ RAG (استرجاع المعرفة)
# ============================================================
"""وحدة المعرفة — تخزين واسترجاع المراجع وأفضل الممارسات"""

import logging
from typing import List, Dict, Any, Optional
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.documents import Document

logger = logging.getLogger(__name__)


class KnowledgeModule:
    """وحدة المعرفة — تحاكي وحدة المعرفة في Manus AI"""

    def __init__(self, persist_dir: str = "./data/chroma",
                 collection_name: str = "manus_knowledge"):
        self.persist_dir = persist_dir
        self.collection_name = collection_name
        self._chroma = None
        self._embeddings = None
        self._retriever = None

    def _init_chroma(self):
        """تهيئة ChromaDB"""
        if self._chroma is not None:
            return

        try:
            from langchain_community.vectorstores import Chroma
            from langchain_openai import OpenAIEmbeddings

            self._embeddings = OpenAIEmbeddings()
            self._chroma = Chroma(
                persist_directory=self.persist_dir,
                embedding_function=self._embeddings,
                collection_name=self.collection_name
            )
            self._retriever = self._chroma.as_retriever(
                search_kwargs={"k": 5}
            )
            logger.info("تم تهيئة وحدة المعرفة بنجاح")
        except Exception as e:
            logger.error(f"خطأ في تهيئة ChromaDB: {e}")
            # fallback to simple in-memory
            self._chroma = None

    def add_knowledge(self, content: str, metadata: Dict[str, Any] = None):
        """
        إضافة معرفة جديدة إلى قاعدة البيانات.

        Args:
            content: المحتوى المراد إضافته
            metadata: بيانات وصفية إضافية
        """
        self._init_chroma()
        if self._chroma is None:
            return

        doc = Document(page_content=content, metadata=metadata or {})
        self._chroma.add_documents([doc])
        logger.info(f"تمت إضافة معرفة جديدة: {len(content)} حرف")

    def add_knowledge_batch(self, documents: List[Dict[str, str]]):
        """
        إضافة دفعة من المعارف.

        Args:
            documents: قائمة من {content, metadata}
        """
        self._init_chroma()
        if self._chroma is None:
            return

        docs = [
            Document(
                page_content=d["content"],
                metadata=d.get("metadata", {})
            )
            for d in documents
        ]
        self._chroma.add_documents(docs)
        logger.info(f"تمت إضافة {len(docs)} وثيقة معرفة")

    def retrieve(self, query: str, k: int = 5) -> List[Dict[str, Any]]:
        """
        استرجاع المعرفة ذات الصلة بالاستعلام.

        Args:
            query: استعلام البحث
            k: عدد النتائج

        Returns:
            قائمة من النتائج مع المحتوى والبيانات الوصفية
        """
        self._init_chroma()
        if self._retriever is None:
            return []

        try:
            docs = self._retriever.invoke(query)
            return [
                {
                    "content": doc.page_content,
                    "metadata": doc.metadata
                }
                for doc in docs[:k]
            ]
        except Exception as e:
            logger.error(f"خطأ في استرجاع المعرفة: {e}")
            return []

    def get_relevant_knowledge(self, task: str) -> str:
        """
        الحصول على المعرفة ذات الصلة بمهمة وتنسيقها كنص.

        Args:
            task: وصف المهمة

        Returns:
            المعرفة ذات الصلة كنص
        """
        results = self.retrieve(task)
        if not results:
            return "لا توجد معرفة ذات صلة متاحة."

        output_lines = ["📚 المعرفة ذات الصلة:"]
        for i, r in enumerate(results, 1):
            content = r["content"][:500]
            metadata = r.get("metadata", {})
            source = metadata.get("source", "غير معروف")
            output_lines.append(f"\n{i}. [المصدر: {source}]")
            output_lines.append(f"   {content}")

        return '\n'.join(output_lines)


# معرفة افتراضية (أفضل الممارسات لوكيل AI)
DEFAULT_KNOWLEDGE = [
    {
        "content": "عند البحث على الويب، استخدم 3-5 كلمات مفتاحية محددة. لا تستخدم استعلامات طويلة.",
        "metadata": {"category": "search", "type": "best_practice"}
    },
    {
        "content": "عند كتابة الملفات، استخدم أدوات الملفات المخصصة بدلاً من أوامر shell لتجنب مشاكل الهروب.",
        "metadata": {"category": "files", "type": "best_practice"}
    },
    {
        "content": "عند تنفيذ كود Python، استخدم نهج CodeAct لكتابة وتنفيذ الكود ديناميكياً.",
        "metadata": {"category": "code", "type": "best_practice"}
    },
    {
        "content": "عند فشل أداة، تحقق من اسم الأداة والوسائط، ثم حاول إصلاح المشكلة بناءً على رسالة الخطأ.",
        "metadata": {"category": "error_handling", "type": "best_practice"}
    },
    {
        "content": "اجري إجراءً واحداً فقط في كل دورة من حلقة الوكيل. لا تحاول القيام بكل شيء دفعة واحدة.",
        "metadata": {"category": "agent_loop", "type": "best_practice"}
    },
    {
        "content": "عند تصفح الويب، ارجع العناصر في الإطار المرئي فقط بصيغة index[:]<tag>text</tag>.",
        "metadata": {"category": "browser", "type": "best_practice"}
    },
]
