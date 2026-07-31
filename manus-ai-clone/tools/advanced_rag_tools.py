# ============================================================
# tools/advanced_rag_tools.py — أدوات RAG المحسّنة
# ============================================================
"""
أدوات نظام RAG المحسّن للوكلاء:
- البحث في قاعدة المعرفة المحسّنة
- إضافة ملفات PDF مع استخراج الجداول
- إضافة مستندات عامة
"""

from langchain_core.tools import tool
import logging
import os

logger = logging.getLogger(__name__)


@tool
def advanced_knowledge_search(query: str, top_k: int = 5) -> str:
    """
    البحث في قاعدة المعرفة باستخدام نظام RAG المحسّن.
    يدعم البحث الهجين (Hybrid Search) وإعادة الترتيب الذكي (Reranking).

    Args:
        query: استعلام البحث
        top_k: عدد النتائج (افتراضي 5)

    Returns:
        المعرفة ذات الصلة بتنسيق منظم
    """
    try:
        from modules.advanced_rag import AdvancedRAG

        persist_dir = os.getenv("CHROMA_PERSIST_DIR", "./data/chroma")
        collection = os.getenv("CHROMA_COLLECTION_NAME", "manus_knowledge")

        rag = AdvancedRAG(
            persist_dir=persist_dir,
            collection_name=collection,
            top_k=top_k + 5,  # نحتاج أكثر للـ reranking
            rerank_top_k=top_k,
        )

        results = rag.retrieve(query)

        if not results:
            return f"📚 لا توجد معرفة ذات صلة بالبحث: '{query}'"

        lines = [f"📚 نتائج البحث المحسّن عن '{query}' ({len(results)} نتيجة):\n"]
        for i, r in enumerate(results, 1):
            content = r["content"][:400]
            source = r.get("metadata", {}).get("source", "غير معروف")
            score = r.get("score", 0)
            lines.append(f"{i}. [الصلة: {score:.2f} | المصدر: {source}]")
            lines.append(f"   {content}\n")

        return "\n".join(lines)

    except Exception as e:
        return f"❌ خطأ في البحث المتقدم: {str(e)[:500]}"


@tool
def add_pdf_to_knowledge(pdf_path: str, category: str = "general") -> str:
    """
    إضافة ملف PDF إلى قاعدة المعرفة مع استخراج النصوص والجداول.

    Args:
        pdf_path: مسار ملف PDF
        category: فئة المستند: "general", "technical", "research", "security"

    Returns:
        تأكيد الإضافة
    """
    try:
        from modules.advanced_rag import AdvancedRAG

        persist_dir = os.getenv("CHROMA_PERSIST_DIR", "./data/chroma")
        collection = os.getenv("CHROMA_COLLECTION_NAME", "manus_knowledge")

        if not os.path.exists(pdf_path):
            return f"❌ ملف PDF غير موجود: {pdf_path}"

        rag = AdvancedRAG(persist_dir=persist_dir, collection_name=collection)
        metadata = {
            "source": pdf_path,
            "type": "pdf",
            "category": category,
        }

        success = rag.add_pdf(pdf_path, metadata)

        if success:
            return f"✅ تمت إضافة PDF إلى قاعدة المعرفة: {pdf_path}"
        else:
            return f"❌ فشل في إضافة PDF: {pdf_path}"

    except Exception as e:
        return f"❌ خطأ: {str(e)[:500]}"


@tool
def add_text_to_knowledge(text: str, source: str = "manual", category: str = "general") -> str:
    """
    إضافة نص إلى قاعدة المعرفة.

    Args:
        text: المحتوى النصي المراد إضافته
        source: مصدر النص (اسم الملف أو المصدر)
        category: فئة المستند

    Returns:
        تأكيد الإضافة
    """
    try:
        from modules.advanced_rag import AdvancedRAG

        persist_dir = os.getenv("CHROMA_PERSIST_DIR", "./data/chroma")
        collection = os.getenv("CHROMA_COLLECTION_NAME", "manus_knowledge")

        rag = AdvancedRAG(persist_dir=persist_dir, collection_name=collection)
        metadata = {
            "source": source,
            "category": category,
            "content_type": "text",
        }

        success = rag.add_document(text, metadata)

        if success:
            return f"✅ تمت إضافة النص إلى قاعدة المعرفة ({len(text)} حرف)"
        else:
            return "❌ فشل في إضافة النص"

    except Exception as e:
        return f"❌ خطأ: {str(e)[:500]}"


@tool
def knowledge_base_stats() -> str:
    """
    عرض إحصائيات قاعدة المعرفة.

    Returns:
        إحصائيات مفصلة عن قاعدة المعرفة
    """
    try:
        from modules.advanced_rag import AdvancedRAG

        persist_dir = os.getenv("CHROMA_PERSIST_DIR", "./data/chroma")
        collection = os.getenv("CHROMA_COLLECTION_NAME", "manus_knowledge")

        rag = AdvancedRAG(persist_dir=persist_dir, collection_name=collection)
        stats = rag.get_stats()

        lines = ["📊 إحصائيات قاعدة المعرفة:\n"]
        for key, value in stats.items():
            lines.append(f"  {key}: {value}")

        return "\n".join(lines)

    except Exception as e:
        return f"❌ خطأ: {str(e)[:500]}"


# قائمة كل أدوات RAG المحسّنة
ADVANCED_RAG_TOOLS = [
    advanced_knowledge_search,
    add_pdf_to_knowledge,
    add_text_to_knowledge,
    knowledge_base_stats,
]
