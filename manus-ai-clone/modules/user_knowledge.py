# ============================================================
# modules/user_knowledge.py — وحدة قاعدة المعرفة الذكية (RAG)
# ============================================================
"""
وحدة قاعدة المعرفة الذكية للمستخدم.

تقوم بـ:
1. استقبال الملفات (PDF, TXT, DOCX, MD, CSV)
2. تقطيع النص لأجزاء ذكية (Smart Chunking)
3. تحويل الأجزاء لمتجهات (Embeddings)
4. تخزينها في ChromaDB (قاعدة بيانات متجهية)
5. البحث الدلالي (Semantic Search) عند السؤال

البنية:
  ChromaDB (data/chroma/user_knowledge/)
    └── مجموعة: user_knowledge
        └── كل سجل: {id, text, embedding, metadata: {file, page, date}}

نماذج Embedding (بترتيب الأولوية):
  1. OpenAI text-embedding-3-small (إذا توفر OPENAI_API_KEY)
  2. SentenceTransformers محلي (paraphrase-multilingual-MiniLM — يدعم العربية)
  3. HuggingFace Inference API (إذا توفر HF_TOKEN)
"""

from __future__ import annotations

import hashlib
import logging
import os
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

# --- مسار التخزين ---
_BASE_DIR = Path(__file__).resolve().parent.parent
_DATA_DIR = _BASE_DIR / "data"
_CHROMA_DIR = _DATA_DIR / "chroma"
_USER_KB_DIR = _CHROMA_DIR / "user_knowledge"

# إنشاء المجلدات
for d in [_DATA_DIR, _CHROMA_DIR, _USER_KB_DIR]:
    d.mkdir(parents=True, exist_ok=True)

COLLECTION_NAME = "user_knowledge"


# ============================================================
# مدير Embedding — يكتشف النموذج المتاح تلقائياً
# ============================================================
class EmbeddingManager:
    """
    يكتشف نموذج Embedding المتاح تلقائياً:
      1. OpenAI (إذا OPENAI_API_KEY)
      2. SentenceTransformers محلي (مجاني، يدعم العربية)
    """

    _instance = None
    _embedding_function = None
    _provider = None

    @classmethod
    def get_embedding_function(cls) -> Any:
        """الحصول على دالة Embedding المتاحة."""
        if cls._embedding_function is not None:
            return cls._embedding_function

        # --- 1) OpenAI ---
        try:
            api_key = os.getenv("OPENAI_API_KEY")
            if api_key:
                from langchain_openai import OpenAIEmbeddings
                cls._embedding_function = OpenAIEmbeddings(
                    model="text-embedding-3-small",
                    api_key=api_key,
                )
                cls._provider = "openai"
                logger.info("[Embedding] استخدام OpenAI text-embedding-3-small")
                return cls._embedding_function
        except Exception as e:
            logger.warning(f"[Embedding] فشل OpenAI: {e}")

        # --- 2) SentenceTransformers محلي ---
        try:
            from langchain_community.embeddings import HuggingFaceEmbeddings
            # نموذج متعدد اللغات يدعم العربية ممتاز
            model_name = os.getenv(
                "LOCAL_EMBEDDING_MODEL",
                "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
            )
            cls._embedding_function = HuggingFaceEmbeddings(model_name=model_name)
            cls._provider = "local"
            logger.info(f"[Embedding] استخدام SentenceTransformers محلي: {model_name}")
            return cls._embedding_function
        except Exception as e:
            logger.warning(f"[Embedding] فشل SentenceTransformers: {e}")

        # --- 3) ChromaDB default embedding (all-MiniLM-L6-v2 عبر onnx) ---
        try:
            import chromadb.utils.embedding_functions as ef
            cls._embedding_function = ef.DefaultEmbeddingFunction()
            cls._provider = "chroma-default"
            logger.info("[Embedding] استخدام ChromaDB default embedding")
            return cls._embedding_function
        except Exception as e:
            logger.warning(f"[Embedding] فشل ChromaDB default: {e}")

        logger.error("[Embedding] لا يتوفر أي نموذج Embedding!")
        return None

    @classmethod
    def get_provider(cls) -> str:
        """إرجاع المزود الحالي."""
        return cls._provider or "none"


# ============================================================
# تقطيع ذكي (Smart Chunking)
# ============================================================
def smart_chunk(
    text: str,
    chunk_size: int = 1000,
    chunk_overlap: int = 200,
) -> List[str]:
    """
    تقطيع النص لأجزاء ذكية.

    الاستراتيجية:
      1. تقسيم النص لفقرات (بـ \\n\\n)
      2. تجميع الفقرات حتى تصل chunk_size كلمة
      3. إذا الفقرة طويلة، تقسيمها لجمل
      4. تداخل chunk_overlap كلمة بين الأجزاء

    Args:
        text: النص الأصلي
        chunk_size: حجم الجزء بالكلمة (افتراضي 1000)
        chunk_overlap: التداخل بالكلمة (افتراضي 200)

    Returns:
        قائمة الأجزاء
    """
    if not text or not text.strip():
        return []

    # تقسيم لفقرات
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]

    chunks = []
    current_chunk = ""
    current_words = 0

    for para in paragraphs:
        para_words = len(para.split())

        # إذا الفقرة كبيرة جداً — تقسيمها لجمل
        if para_words > chunk_size:
            sentences = _split_sentences(para)
            for sentence in sentences:
                sent_words = len(sentence.split())
                if current_words + sent_words > chunk_size and current_chunk:
                    chunks.append(current_chunk.strip())
                    # التداخل: آخر chunk_overlap كلمة
                    if chunk_overlap > 0:
                        words = current_chunk.split()
                        current_chunk = " ".join(words[-chunk_overlap:]) if len(words) > chunk_overlap else ""
                        current_words = len(current_chunk.split())
                    else:
                        current_chunk = ""
                        current_words = 0
                current_chunk += " " + sentence if current_chunk else sentence
                current_words += sent_words
        else:
            # الفقرة صغيرة — إضافتها للجزء الحالي
            if current_words + para_words > chunk_size and current_chunk:
                chunks.append(current_chunk.strip())
                if chunk_overlap > 0:
                    words = current_chunk.split()
                    current_chunk = " ".join(words[-chunk_overlap:]) if len(words) > chunk_overlap else ""
                    current_words = len(current_chunk.split())
                else:
                    current_chunk = ""
                    current_words = 0
            current_chunk += "\n\n" + para if current_chunk else para
            current_words += para_words

    # الجزء الأخير
    if current_chunk.strip():
        chunks.append(current_chunk.strip())

    return chunks


def _split_sentences(text: str) -> List[str]:
    """تقسيم النص لجمل — يدعم العربية والإنجليزية."""
    import re
    # تقسيم بـ . ! ? ؟ .، ؛
    sentences = re.split(r'(?<=[.!?؟])\s+', text)
    return [s.strip() for s in sentences if s.strip()]


# ============================================================
# مدير قاعدة المعرفة الذكية
# ============================================================
class UserKnowledgeBase:
    """
    مدير قاعدة المعرفة الذكية للمستخدم.

    يوفر:
      - ingest_files(paths): فهرسة ملفات وتحويلها لقاعدة معرفة ذكية
      - search(query, k): بحث دلالي
      - search_with_sources(query, k): بحث + مصادر
      - list_files(): عرض الملفات المفهرسة
      - clear(): مسح القاعدة
      - get_stats(): إحصائيات
    """

    _instance = None
    _collection = None

    @classmethod
    def _get_collection(cls):
        """الحصول على مجموعة ChromaDB (lazy initialization)."""
        if cls._collection is not None:
            return cls._collection

        try:
            import chromadb

            persist_dir = str(_USER_KB_DIR)
            client = chromadb.PersistentClient(path=persist_dir)

            embedding_fn = EmbeddingManager.get_embedding_function()

            # محاولة الحصول على المجموعة أو إنشائها
            try:
                cls._collection = client.get_collection(
                    name=COLLECTION_NAME,
                    embedding_function=embedding_fn,
                )
            except Exception:
                cls._collection = client.create_collection(
                    name=COLLECTION_NAME,
                    embedding_function=embedding_fn,
                )

            logger.info(f"[KB] ChromaDB جاهز: {persist_dir}")
        except Exception as e:
            logger.error(f"[KB] فشل تهيئة ChromaDB: {e}")
            cls._collection = None

        return cls._collection

    # ----------------------------------------------------------
    # فهرسة ملفات
    # ----------------------------------------------------------
    @classmethod
    def ingest_files(cls, file_paths: List[str]) -> Dict[str, Any]:
        """
        فهرسة ملفات وتحويلها لقاعدة معرفة ذكية.

        Args:
            file_paths: قائمة مسارات الملفات

        Returns:
            {success, files_processed, chunks_added, errors, details}
        """
        from tools.file_readers import read_file, is_supported

        collection = cls._get_collection()
        if collection is None:
            return {
                "success": False,
                "error": "ChromaDB غير متاح",
                "files_processed": 0,
                "chunks_added": 0,
            }

        files_processed = 0
        chunks_added = 0
        errors = []
        details = []

        for file_path in file_paths:
            if not os.path.exists(file_path):
                errors.append(f"الملف غير موجود: {file_path}")
                continue

            if not is_supported(file_path):
                errors.append(f"نوع غير مدعوم: {file_path}")
                continue

            try:
                # قراءة الملف
                pages = read_file(file_path)
                if not pages:
                    errors.append(f"لا يوجد نص: {file_path}")
                    continue

                file_name = os.path.basename(file_path)
                file_chunks = 0

                for page in pages:
                    # تقطيع ذكي
                    chunks = smart_chunk(page["text"])

                    for i, chunk in enumerate(chunks):
                        # معرف فريد
                        chunk_id = hashlib.md5(
                            f"{file_path}_{page['page_number']}_{i}".encode()
                        ).hexdigest()

                        metadata = {
                            "file": file_name,
                            "file_path": file_path,
                            "page_number": page["page_number"],
                            "file_type": page["file_type"],
                            "chunk_index": i,
                            "date_indexed": str(int(time.time())),
                        }

                        try:
                            collection.upsert(
                                ids=[chunk_id],
                                documents=[chunk],
                                metadatas=[metadata],
                            )
                            file_chunks += 1
                            chunks_added += 1
                        except Exception as e:
                            errors.append(f"فشل تخزين جزء {i} من {file_name}: {e}")

                files_processed += 1
                details.append({
                    "file": file_name,
                    "pages": len(pages),
                    "chunks": file_chunks,
                })
                logger.info(f"[KB] فُهرس {file_name}: {file_chunks} جزء")

            except Exception as e:
                errors.append(f"خطأ في معالجة {file_path}: {e}")

        return {
            "success": files_processed > 0,
            "files_processed": files_processed,
            "chunks_added": chunks_added,
            "errors": errors,
            "details": details,
        }

    # ----------------------------------------------------------
    # فهرسة مجلد كامل
    # ----------------------------------------------------------
    @classmethod
    def ingest_directory(cls, directory: str) -> Dict[str, Any]:
        """
        فهرسة كل الملفات المدعومة في مجلد (بشكل متكرر).
        """
        from tools.file_readers import find_files_in_directory

        if not os.path.isdir(directory):
            return {
                "success": False,
                "error": f"المجلد غير موجود: {directory}",
                "files_processed": 0,
                "chunks_added": 0,
            }

        files = find_files_in_directory(directory)
        if not files:
            return {
                "success": False,
                "error": f"لا توجد ملفات مدعومة في: {directory}",
                "files_processed": 0,
                "chunks_added": 0,
            }

        logger.info(f"[KB] بدء فهرسة {len(files)} ملف من {directory}")
        return cls.ingest_files(files)

    # ----------------------------------------------------------
    # البحث الدلالي
    # ----------------------------------------------------------
    @classmethod
    def search(
        cls,
        query: str,
        k: int = 5,
        where: Optional[Dict] = None,
    ) -> List[Dict[str, Any]]:
        """
        البحث الدلالي في قاعدة المعرفة.

        Args:
            query: نص الاستعلام
            k: عدد النتائج (افتراضي 5)
            where: تصفية metadata (مثل {"file": "notes.pdf"})

        Returns:
            قائمة من {text, file, page_number, score, metadata}
        """
        collection = cls._get_collection()
        if collection is None:
            return []

        try:
            kwargs = {
                "query_texts": [query],
                "n_results": k,
            }
            if where:
                kwargs["where"] = where

            results = collection.query(**kwargs)

            if not results or not results.get("documents"):
                return []

            documents = results["documents"][0] if results["documents"] else []
            metadatas = results["metadatas"][0] if results.get("metadatas") else []
            distances = results["distances"][0] if results.get("distances") else []
            ids = results["ids"][0] if results.get("ids") else []

            output = []
            for i, doc in enumerate(documents):
                meta = metadatas[i] if i < len(metadatas) else {}
                dist = distances[i] if i < len(distances) else 0.0
                output.append({
                    "id": ids[i] if i < len(ids) else "",
                    "text": doc,
                    "file": meta.get("file", "غير معروف"),
                    "file_path": meta.get("file_path", ""),
                    "page_number": meta.get("page_number", "1"),
                    "file_type": meta.get("file_type", ""),
                    "score": round(1 - dist, 3),  # تحويل المسافة لدرجة تشابه
                    "metadata": meta,
                })

            return output
        except Exception as e:
            logger.error(f"[KB] خطأ في البحث: {e}")
            return []

    # ----------------------------------------------------------
    # البحث + تنسيق للمستخدم
    # ----------------------------------------------------------
    @classmethod
    def search_formatted(cls, query: str, k: int = 5) -> str:
        """
        البحث + تنسيق النتائج كنص مقروء.
        """
        results = cls.search(query, k=k)

        if not results:
            return f"🔍 لم يتم العثور على نتائج في قاعدة المعرفة المحلية للاستعلام: '{query}'"

        lines = [f"📚 نتائج البحث في قاعدة المعرفة المحلية عن '{query}' ({len(results)} نتيجة):\n"]

        for i, r in enumerate(results, 1):
            file_name = r.get("file", "غير معروف")
            page = r.get("page_number", "1")
            text = r.get("text", "")
            score = r.get("score", 0)

            lines.append(f"{i}. 📄 {file_name} (صفحة {page}) — تشابه: {score}")
            lines.append(f"   📝 {text[:500]}{'...' if len(text) > 500 else ''}")
            lines.append("")

        return "\n".join(lines)

    # ----------------------------------------------------------
    # قائمة الملفات المفهرسة
    # ----------------------------------------------------------
    @classmethod
    def list_files(cls) -> Dict[str, Any]:
        """
        عرض الملفات المفهرسة + عدد الأجزاء لكل ملف.
        """
        collection = cls._get_collection()
        if collection is None:
            return {"files": [], "total_chunks": 0, "error": "ChromaDB غير متاح"}

        try:
            all_data = collection.get()
            metadatas = all_data.get("metadatas", [])
            ids = all_data.get("ids", [])

            file_counts: Dict[str, Dict] = {}
            for meta in metadatas:
                if not meta:
                    continue
                file_name = meta.get("file", "غير معروف")
                if file_name not in file_counts:
                    file_counts[file_name] = {
                        "file": file_name,
                        "file_path": meta.get("file_path", ""),
                        "file_type": meta.get("file_type", ""),
                        "date_indexed": meta.get("date_indexed", ""),
                        "chunks": 0,
                    }
                file_counts[file_name]["chunks"] += 1

            files_list = sorted(file_counts.values(), key=lambda x: x["file"])

            return {
                "files": files_list,
                "total_chunks": len(ids),
                "total_files": len(files_list),
            }
        except Exception as e:
            logger.error(f"[KB] خطأ في list_files: {e}")
            return {"files": [], "total_chunks": 0, "error": str(e)}

    # ----------------------------------------------------------
    # مسح القاعدة
    # ----------------------------------------------------------
    @classmethod
    def clear(cls) -> Dict[str, Any]:
        """
        مسح قاعدة المعرفة المحلية بالكامل.
        """
        try:
            import chromadb
            client = chromadb.PersistentClient(path=str(_USER_KB_DIR))
            client.delete_collection(name=COLLECTION_NAME)
            cls._collection = None
            logger.info("[KB] تم مسح قاعدة المعرفة المحلية")
            return {"success": True, "message": "تم مسح قاعدة المعرفة المحلية"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    # ----------------------------------------------------------
    # إحصائيات
    # ----------------------------------------------------------
    @classmethod
    def get_stats(cls) -> Dict[str, Any]:
        """
        إحصائيات قاعدة المعرفة.
        """
        info = cls.list_files()
        return {
            "total_files": info.get("total_files", 0),
            "total_chunks": info.get("total_chunks", 0),
            "embedding_provider": EmbeddingManager.get_provider(),
            "storage_path": str(_USER_KB_DIR),
            "files": info.get("files", []),
        }
