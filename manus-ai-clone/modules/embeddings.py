# ============================================================
# modules/embeddings.py — واجهة إدارة نماذج التضمين (Embeddings)
# ============================================================
"""
واجهة موحّدة لإدارة نماذج التضمين (Embedding Models).

تُعيد تصدير EmbeddingManager من modules/user_knowledge.py
لإصلاح المرجع في الـ README والمستندات.

يدعم:
- نماذج sentence-transformers المحلية (افتراضي)
- نماذج BGE-M3 (متعدد اللغات، الأفضل للعربية)
- نماذج OpenAI (عبر API)
- nomic-embed-text عبر Ollama
- LM Studio embedding endpoint
"""

import logging
import os
from typing import List, Optional

logger = logging.getLogger(__name__)

# إعادة تصدير EmbeddingManager من user_knowledge
from .user_knowledge import EmbeddingManager

# ===== تكوين نموذج التضمين الموصى به =====

# نموذج BGE-M3 — متعدد اللغات (الأفضل للعربية من الوثيقة)
BGE_M3_MODEL = "BAAI/bge-m3"

# النموذج الافتراضي الحالي (متعدد اللغات)
DEFAULT_EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL",
    "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
)

# قائمة النماذج المدعومة مع أحجامها
SUPPORTED_EMBEDDING_MODELS = {
    "multilingual-minilm": {
        "id": "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
        "dim": 384,
        "languages": "متعدد اللغات",
        "size": "~120MB",
    },
    "bge-m3": {
        "id": BGE_M3_MODEL,
        "dim": 1024,
        "languages": "متعدد اللغات (100+ لغة)",
        "size": "~2.3GB",
    },
    "bge-large-ar": {
        "id": "BAAI/bge-large-zh-v1.5",
        "dim": 1024,
        "languages": "الصينية + الإنجليزية",
        "size": "~1.3GB",
    },
    "nomic-embed": {
        "id": "nomic-ai/nomic-embed-text-v1",
        "dim": 768,
        "languages": "الإنجليزية",
        "size": "~550MB",
    },
}


def get_embedding_manager() -> EmbeddingManager:
    """
    الحصول على نسخة من EmbeddingManager (Singleton pattern).

    Returns:
        EmbeddingManager: مدير التضمين الحالي
    """
    return EmbeddingManager


def list_supported_embedding_models() -> str:
    """
    سرد جميع نماذج التضمين المدعومة مع تفاصيلها.

    Returns:
        قائمة منسّقة بالنماذج
    """
    lines = ["📚 نماذج التضمين (Embedding) المدعومة:\n"]
    for name, info in SUPPORTED_EMBEDDING_MODELS.items():
        lines.append(f"  🔹 {name}")
        lines.append(f"     المعرّف: {info['id']}")
        lines.append(f"     الأبعاد: {info['dim']}")
        lines.append(f"     اللغات: {info['languages']}")
        lines.append(f"     الحجم: {info['size']}\n")
    lines.append(f"  📌 النموذج الحالي: {DEFAULT_EMBEDDING_MODEL}")
    lines.append("  💡 لتغيير النموذج: EMBEDDING_MODEL=BAAI/bge-m3 في .env")
    return "\n".join(lines)


def upgrade_to_bge_m3() -> str:
    """
    ترقية نموذج التضمين إلى BGE-M3 (الأفضل للعربية).

    BGE-M3 يدعم:
    - 100+ لغة بما فيها العربية
    - تضمين متعدد الجوانب (dense, sparse, multi-vector)
    - نافذة سياق حتى 8192 رمز

    Returns:
        تعليمات الترقية
    """
    return (
        "✅ ترقية نموذج التضمين إلى BGE-M3\n"
        f"{'─' * 50}\n"
        "📝 الخطوات:\n"
        "1. أضف في .env:\n"
        f"   EMBEDDING_MODEL={BGE_M3_MODEL}\n"
        "   EMBEDDING_DIM=1024\n\n"
        "2. ثبّت الحزم:\n"
        "   pip install sentence-transformers FlagEmbedding\n\n"
        "3. أعد تشغيل النظام — سيُحمّل النموذج تلقائيًا\n\n"
        "📊 المزايا:\n"
        "  • دعم 100+ لغة (بما فيها العربية بدقة عالية)\n"
        "  • نافذة سياق 8192 رمز (أطول من MiniLM بـ 10x)\n"
        "  • تضمين dense + sparse + multi-vector\n"
        "  • دقة أعلى في البحث الهجين (hybrid search)\n\n"
        "⚠️ ملاحظة: حجم النموذج ~2.3GB، يحتاج 4GB+ RAM"
    )


__all__ = [
    "EmbeddingManager",
    "DEFAULT_EMBEDDING_MODEL",
    "BGE_M3_MODEL",
    "SUPPORTED_EMBEDDING_MODELS",
    "get_embedding_manager",
    "list_supported_embedding_models",
    "upgrade_to_bge_m3",
]
