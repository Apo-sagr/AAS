# ============================================================
# tools/knowledge_tools.py — أدوات قاعدة المعرفة المحلية الذكية (RAG)
# ============================================================
"""
أدوات قاعدة المعرفة المحلية الذكية للوكيل.

هذه الأدوات تتيح للوكيل:
1. kb_ingest_files      — استقبال ملفات المستخدم وتحويلها لقاعدة معرفة ذكية (Embeddings + ChromaDB)
2. kb_ingest_directory   — استقبال مجلد كامل من الملفات دفعة واحدة
3. kb_search             — البحث الدلالي (Semantic Search) في قاعدة المعرفة المحلية
4. kb_list_files         — عرض الملفات المخزنة في قاعدة المعرفة
5. kb_stats             — إحصائيات قاعدة المعرفة (عدد الملفات، الأجزاء، نوع الـ Embedding)
6. kb_clear             — مسح قاعدة المعرفة المحلية بالكامل

الميزات:
- تحويل الملفات تلقائياً إلى متجهات (Embeddings) ذكية
- البحث الدلالي يفهم المعنى وليس فقط الكلمات المطابقة
- يدعم العربية والإنجليزية
- يعمل محلياً بالكامل (لا يحتاج إنترنت للبحث)
"""

import logging
from typing import Optional, List
from langchain_core.tools import tool

logger = logging.getLogger(__name__)


# ============================================================
# أداة 1: استقبال ملفات + تحويلها لقاعدة معرفة ذكية
# ============================================================
@tool
def kb_ingest_files(file_paths: List[str]) -> str:
    """
    استقبال ملفات المستخدم وتحويلها إلى قاعدة معرفة ذكية (Vector Database).

    تقوم هذه الأداة بـ:
    1. قراءة محتوى كل ملف (PDF, DOCX, TXT, MD, CSV)
    2. تقسيم النص إلى أجزاء ذكية (Smart Chunking) — ~1000 كلمة مع تداخل 200 كلمة
    3. تحويل كل جزء إلى متجه (Embedding) — يستخدم OpenAI أو SentenceTransformers المحلي
    4. تخزين المتجهات في ChromaDB (قاعدة بيانات متجهة محلية)

    استخدم هذه الأداة عندما يريد المستخدم إضافة ملفاته إلى قاعدة المعرفة المحلية.

    Args:
        file_paths: قائمة مسارات الملفات (مثل: ["/data/notes.txt", "/data/report.pdf"])

    Returns:
        ملخص بنتائج الاستقبال: عدد الملفات الناجحة، عدد الأجزاء، الأخطاء
    """
    try:
        from modules.user_knowledge import UserKnowledgeBase

        if not file_paths:
            return "خطأ: لم يتم تمرير أي مسارات ملفات. يرجى تمرير قائمة بمسارات الملفات."

        result = UserKnowledgeBase.ingest_files(file_paths)

        # صياغة الرد
        if result.get("success", 0) > 0:
            parts = [
                f"✅ تم استقبال {result['success']} ملف بنجاح.",
                f"📊 إجمالي الأجزاء (Chunks): {result.get('total_chunks', 0)}",
            ]
            if result.get("failed", 0) > 0:
                parts.append(f"⚠️ فشل {result['failed']} ملف:")
                for err in result.get("errors", []):
                    parts.append(f"   • {err}")
            parts.append(f"🧠 نوع الـ Embedding: {result.get('embedding_provider', 'غير معروف')}")
            parts.append("\n💡 يمكن الآن البحث في قاعدة المعرفة باستخدام kb_search.")
            return "\n".join(parts)
        else:
            errs = "\n".join(f"   • {e}" for e in result.get("errors", []))
            return f"❌ فشل استقبال جميع الملفات ({result.get('failed', 0)} ملف).\nالأخطاء:\n{errs}"

    except Exception as e:
        logger.error(f"[KB] خطأ في kb_ingest_files: {e}")
        return f"❌ خطأ غير متوقع: {e}"


# ============================================================
# أداة 2: استقبال مجلد كامل
# ============================================================
@tool
def kb_ingest_directory(directory_path: str) -> str:
    """
    استقبال جميع الملفات المدعومة في مجلد كامل وتحويلها إلى قاعدة معرفة ذكية.

    تبحث هذه الأداة بشكل متكرر (recursive) في المجلد عن:
    PDF, DOCX, TXT, MD, CSV

    استخدم هذه الأداة عندما يريد المستخدم إضافة مجلد كامل من الملفات.

    Args:
        directory_path: مسار المجلد (مثل: "/data/notes/" أو "./my_documents")

    Returns:
        ملخص بنتائج الاستقبال
    """
    try:
        from modules.user_knowledge import UserKnowledgeBase

        if not directory_path:
            return "خطأ: لم يتم تمرير مسار المجلد."

        result = UserKnowledgeBase.ingest_directory(directory_path)

        if result.get("success", 0) > 0:
            parts = [
                f"✅ تم استقبال {result['success']} ملف من المجلد.",
                f"📁 المجلد: {directory_path}",
                f"📊 إجمالي الأجزاء (Chunks): {result.get('total_chunks', 0)}",
            ]
            if result.get("failed", 0) > 0:
                parts.append(f"⚠️ فشل {result['failed']} ملف.")
            parts.append("\n💡 يمكن الآن البحث باستخدام kb_search.")
            return "\n".join(parts)
        else:
            return f"❌ لم يتم العثور على ملفات مدعومة في: {directory_path}"

    except Exception as e:
        logger.error(f"[KB] خطأ في kb_ingest_directory: {e}")
        return f"❌ خطأ غير متوقع: {e}"


# ============================================================
# أداة 3: البحث الدلالي في قاعدة المعرفة المحلية
# ============================================================
@tool
def kb_search(query: str, k: int = 5) -> str:
    """
    البحث الدلالي (Semantic Search) في قاعدة المعرفة المحلية.

    تبحث هذه الأداة في الملفات التي تم استقبالها سابقاً (عبر kb_ingest_files أو kb_ingest_directory).
    تستخدم البحث الدلالي الذي يفهم المعنى وليس فقط الكلمات المطابقة.

    استخدم هذه الأداة عندما:
    - يريد المستخدم البحث عن معلومات في ملفاته المحلية
    - يتم تفعيل خيار "قاعدة البيانات المحلية" في الواجهة
    - تحتاج إلى معلومات من ملفات المستخدم بدلاً من البحث في الإنترنت

    Args:
        query: سؤال أو استعلام البحث (مثل: "ما هو موضوع ملف notes.txt؟" أو "معلومات عن X")
        k: عدد النتائج المراد إرجاعها (افتراضي 5)

    Returns:
        النتائج المنسقة مع المصادر (اسم الملف، رقم الصفحة، نسبة التطابق)
    """
    try:
        from modules.user_knowledge import UserKnowledgeBase

        result = UserKnowledgeBase.search_formatted(query, k=k)

        if "لا توجد" in result or "فارغة" in result:
            return (
                result + "\n\n💡 يرجى أولاً استقبال الملفات باستخدام kb_ingest_files "
                "أو kb_ingest_directory قبل البحث."
            )

        return result

    except Exception as e:
        logger.error(f"[KB] خطأ في kb_search: {e}")
        return f"❌ خطأ في البحث: {e}"


# ============================================================
# أداة 4: عرض الملفات المخزنة
# ============================================================
@tool
def kb_list_files() -> str:
    """
    عرض قائمة بالملفات المخزنة في قاعدة المعرفة المحلية.

    استخدم هذه الأداة لمعرفة:
    - ما هي الملفات التي تم استقبالها
    - عدد الأجزاء (Chunks) لكل ملف
    - نوع كل ملف (PDF, TXT, ...)
    - تاريخ الاستقبال

    Returns:
        قائمة منسقة بالملفات المخزنة
    """
    try:
        from modules.user_knowledge import UserKnowledgeBase

        info = UserKnowledgeBase.list_files()

        if info.get("total_files", 0) == 0:
            return "📭 قاعدة المعرفة المحلية فارغة. استخدم kb_ingest_files لإضافة ملفات."

        lines = [
            f"📁 الملفات في قاعدة المعرفة المحلية ({info['total_files']} ملف):",
            f"📊 إجمالي الأجزاء: {info['total_chunks']}",
            "",
        ]

        for f in info.get("files", []):
            lines.append(
                f"   • {f['file']} "
                f"({f.get('file_type', '?')}) — {f.get('chunks', 0)} جزء"
            )

        return "\n".join(lines)

    except Exception as e:
        logger.error(f"[KB] خطأ في kb_list_files: {e}")
        return f"❌ خطأ: {e}"


# ============================================================
# أداة 5: إحصائيات قاعدة المعرفة
# ============================================================
@tool
def kb_stats() -> str:
    """
    عرض إحصائيات قاعدة المعرفة المحلية الذكية.

    تتضمن الإحصائيات:
    - عدد الملفات الكلي
    - عدد الأجزاء (Chunks) الكلي
    - نوع الـ Embedding المستخدم (OpenAI / SentenceTransformers / إلخ)
    - مسار التخزين

    Returns:
        إحصائيات منسقة
    """
    try:
        from modules.user_knowledge import UserKnowledgeBase

        stats = UserKnowledgeBase.get_stats()

        lines = [
            "📊 إحصائيات قاعدة المعرفة المحلية الذكية:",
            f"   • إجمالي الملفات: {stats.get('total_files', 0)}",
            f"   • إجمالي الأجزاء (Chunks): {stats.get('total_chunks', 0)}",
            f"   • نوع الـ Embedding: {stats.get('embedding_provider', 'غير معروف')}",
            f"   • مسار التخزين: {stats.get('storage_path', '')}",
        ]

        return "\n".join(lines)

    except Exception as e:
        logger.error(f"[KB] خطأ في kb_stats: {e}")
        return f"❌ خطأ: {e}"


# ============================================================
# أداة 6: مسح قاعدة المعرفة
# ============================================================
@tool
def kb_clear() -> str:
    """
    مسح قاعدة المعرفة المحلية بالكامل.

    تحذير: هذا يحذف جميع الملفات والأجزاء المخزنة. لا يمكن التراجع.

    Returns:
        رسالة تأكيد المسح
    """
    try:
        from modules.user_knowledge import UserKnowledgeBase

        result = UserKnowledgeBase.clear()

        if result.get("success"):
            return "✅ تم مسح قاعدة المعرفة المحلية بالكامل."
        else:
            return f"❌ فشل المسح: {result.get('error', 'خطأ غير معروف')}"

    except Exception as e:
        logger.error(f"[KB] خطأ في kb_clear: {e}")
        return f"❌ خطأ: {e}"


# ============================================================
# تجميع الأدوات
# ============================================================
KNOWLEDGE_TOOLS = [
    kb_ingest_files,
    kb_ingest_directory,
    kb_search,
    kb_list_files,
    kb_stats,
    kb_clear,
]
