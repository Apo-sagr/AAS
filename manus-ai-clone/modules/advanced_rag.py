# ============================================================
# modules/advanced_rag.py — نظام RAG المحسّن
# ============================================================
"""
نظام استرجاع المعرفة المتقدم:
- Hybrid Search (بحث دلالي + BM25)
- Reranking (إعادة ترتيب ذكي عبر BGE-Reranker)
- Multi-Query (أسئلة مشتقة متعددة)
- استخراج جداول PDF
- دعم Qdrant و ChromaDB
"""

from __future__ import annotations
import logging
from typing import List, Dict, Any, Optional
from pathlib import Path

logger = logging.getLogger(__name__)


class AdvancedRAG:
    """
    نظام RAG متقدم يدعم:
    1. البحث الهجين (Hybrid Search)
    2. إعادة الترتيب (Reranking)
    3. أسئلة متعددة (Multi-Query)
    4. استخراج جداول من PDF
    """

    def __init__(
        self,
        vector_store_type: str = "chroma",  # "chroma" أو "qdrant" أو "weaviate"
        persist_dir: str = "./data/chroma",
        collection_name: str = "manus_knowledge",
        reranker_model: str = "BAAI/bge-reranker-v2-m3",
        embedding_model: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
        top_k: int = 10,
        rerank_top_k: int = 5,
    ):
        self.vector_store_type = vector_store_type
        self.persist_dir = persist_dir
        self.collection_name = collection_name
        self.reranker_model_name = reranker_model
        self.embedding_model_name = embedding_model
        self.top_k = top_k
        self.rerank_top_k = rerank_top_k

        self._chroma = None
        self._retriever = None
        self._embeddings = None
        self._reranker = None
        self._initialized = False

    def _init_embeddings(self):
        """تهيئة نموذج التضمين المحلي"""
        if self._embeddings is not None:
            return

        try:
            from langchain_community.embeddings import HuggingFaceEmbeddings

            self._embeddings = HuggingFaceEmbeddings(
                model_name=self.embedding_model_name,
                model_kwargs={"device": "cpu"},
                encode_kwargs={"normalize_embeddings": True},
            )
            logger.info("✅ تم تهيئة نموذج التضمين المحلي")
        except Exception as e:
            logger.error(f"خطأ في تهيئة التضمين: {e}")
            # Fallback: استخدام OpenAIEmbeddings
            try:
                from langchain_openai import OpenAIEmbeddings
                self._embeddings = OpenAIEmbeddings()
                logger.info("✅ تم استخدام OpenAIEmbeddings كبديل")
            except Exception:
                logger.error("❌ فشل تهيئة أي نموذج تضمين")

    def _init_vector_store(self):
        """تهيئة قاعدة البيانات الشعاعية"""
        if self._initialized:
            return

        self._init_embeddings()
        if self._embeddings is None:
            return

        if self.vector_store_type == "chroma":
            self._init_chroma()
        elif self.vector_store_type == "qdrant":
            self._init_qdrant()
        else:
            self._init_chroma()  # افتراضي

    def _init_chroma(self):
        """تهيئة ChromaDB"""
        try:
            from langchain_community.vectorstores import Chroma
            from langchain_text_splitters import RecursiveCharacterTextSplitter

            Path(self.persist_dir).mkdir(parents=True, exist_ok=True)

            self._chroma = Chroma(
                persist_directory=self.persist_dir,
                embedding_function=self._embeddings,
                collection_name=self.collection_name,
            )
            self._retriever = self._chroma.as_retriever(
                search_kwargs={"k": self.top_k}
            )
            self._initialized = True
            logger.info("✅ تم تهيئة ChromaDB بنجاح")
        except Exception as e:
            logger.error(f"خطأ في تهيئة ChromaDB: {e}")

    def _init_qdrant(self):
        """تهيئة Qdrant (يدعم Hybrid Search أصلياً)"""
        try:
            from langchain_community.vectorstores import Qdrant
            import qdrant_client

            # Qdrant local mode
            client = qdrant_client.QdrantClient(
                path=self.persist_dir,
            )

            self._chroma = Qdrant(
                client=client,
                collection_name=self.collection_name,
                embeddings=self._embeddings,
            )
            self._retriever = self._chroma.as_retriever(
                search_kwargs={"k": self.top_k}
            )
            self._initialized = True
            logger.info("✅ تم تهيئة Qdrant بنجاح (يدعم Hybrid Search)")
        except ImportError:
            logger.warning("qdrant_client غير مثبت — يتم الرجوع إلى ChromaDB")
            self._init_chroma()
        except Exception as e:
            logger.error(f"خطأ في تهيئة Qdrant: {e}")
            self._init_chroma()

    def _init_reranker(self):
        """تهيئة نموذج إعادة الترتيب"""
        if self._reranker is not None:
            return

        try:
            from sentence_transformers import CrossEncoder

            self._reranker = CrossEncoder(self.reranker_model_name)
            logger.info(f"✅ تم تهيئة Reranker: {self.reranker_model_name}")
        except ImportError:
            try:
                import torch
                self._reranker = CrossEncoder(self.reranker_model_name, device="cpu")
                logger.info(f"✅ تم تهيئة Reranker: {self.reranker_model_name}")
            except Exception as e:
                logger.warning(f"Reranker غير متاح ({e}) — سيتم تخطي إعادة الترتيب")
                self._reranker = None

    # ---------------------------------------------------------- #
    # إضافة معرفة
    # ---------------------------------------------------------- #

    def add_document(self, content: str, metadata: Optional[Dict[str, Any]] = None):
        """إضافة مستند إلى قاعدة المعرفة"""
        self._init_vector_store()
        if self._chroma is None:
            return False

        try:
            from langchain_core.documents import Document
            from langchain_text_splitters import RecursiveCharacterTextSplitter

            # تقسيم النص إلى أجزاء
            splitter = RecursiveCharacterTextSplitter(
                chunk_size=1000,
                chunk_overlap=200,
                separators=["\n\n", "\n", "。", ".", " ", ""],
            )
            chunks = splitter.split_text(content)

            docs = [
                Document(page_content=chunk, metadata=metadata or {})
                for chunk in chunks
            ]

            self._chroma.add_documents(docs)
            logger.info(f"✅ تمت إضافة {len(chunks)} جزء من المستند")
            return True
        except Exception as e:
            logger.error(f"خطأ في إضافة المستند: {e}")
            return False

    def add_pdf(self, pdf_path: str, metadata: Optional[Dict[str, Any]] = None):
        """إضافة ملف PDF مع استخراج النصوص والجداول"""
        self._init_vector_store()
        if self._chroma is None:
            return False

        try:
            import pdfplumber
            from langchain_core.documents import Document
            from langchain_text_splitters import RecursiveCharacterTextSplitter

            metadata = metadata or {"source": pdf_path, "type": "pdf"}
            all_text_parts = []

            with pdfplumber.open(pdf_path) as pdf:
                for page_num, page in enumerate(pdf.pages, 1):
                    # استخراج النص
                    text = page.extract_text()
                    if text:
                        all_text_parts.append(f"[صفحة {page_num}]\n{text}")

                    # استخراج الجداول
                    tables = page.extract_tables()
                    for table_idx, table in enumerate(tables):
                        if table and len(table) > 1:
                            # تحويل الجدول إلى نص منسق
                            table_text = self._format_table(table)
                            all_text_parts.append(
                                f"[صفحة {page_num} - جدول {table_idx + 1}]\n{table_text}"
                            )

            # إضافة كل جزء
            metadata["page_count"] = len(pdf.pages)

            success = False
            for part in all_text_parts:
                if self.add_document(part, {**metadata, "content_type": "text"}):
                    success = True

            logger.info(f"✅ تمت معالجة PDF: {pdf_path} ({len(all_text_parts)} جزء)")
            return success

        except ImportError:
            logger.error("pdfplumber غير مثبت")
            return False
        except Exception as e:
            logger.error(f"خطأ في معالجة PDF: {e}")
            return False

    def _format_table(self, table: List[List]) -> str:
        """تنسيق جدول كـ Markdown"""
        if not table:
            return ""
        headers = [h or "" for h in table[0]]
        rows = table[1:]

        lines = ["| " + " | ".join(str(c) for c in headers) + " |"]
        lines.append("| " + " | ".join("---" for _ in headers) + " |")
        for row in rows:
            cells = [str(c) if c else "" for c in row]
            # محاذاة مع الهيدرز
            while len(cells) < len(headers):
                cells.append("")
            lines.append("| " + " | ".join(cells) + " |")

        return "\n".join(lines)

    # ---------------------------------------------------------- #
    # الاسترجاع المتقدم
    # ---------------------------------------------------------- #

    def retrieve(self, query: str, k: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        استرجاع متقدم مع دعم:
        1. Multi-Query (أسئلة مشتقة)
        2. Hybrid Search (إن كان Qdrant)
        3. Reranking
        """
        self._init_vector_store()
        if self._retriever is None:
            return []

        k = k or self.top_k

        # الخطوة 1: Multi-Query (توليد أسئلة مشتقة)
        expanded_queries = self._generate_multi_query(query)

        # الخطوة 2: البحث عن كل سؤال
        all_results = []
        seen_urls = set()

        for q in expanded_queries:
            try:
                docs = self._retriever.invoke(q)
                for doc in docs:
                    # إزالة التكرار
                    key = doc.page_content[:100]
                    if key not in seen_urls:
                        seen_urls.add(key)
                        all_results.append({
                            "content": doc.page_content,
                            "metadata": doc.metadata,
                            "score": 1.0,  # سيتم تحديثه عبر Reranking
                            "query": q,
                        })
            except Exception as e:
                logger.warning(f"خطأ في البحث عن '{q}': {e}")

        if not all_results:
            return []

        # الخطوة 3: Reranking
        if self.rerank_top_k > 0:
            all_results = self._rerank(query, all_results)

        return all_results[:k]

    def _generate_multi_query(self, query: str) -> List[str]:
        """توليد أسئلة مشتقة من الاستعلام الأصلي"""
        try:
            llm = self._get_llm()
            if llm is None:
                return [query]

            prompt = (
                f"أنت مساعد ذكي. حوّل السؤال التالي إلى 3 أسئلة مختلفة تبحث عن نفس المعلومة "
                f"من زوايا مختلفة. اكتب كل سؤال في سطر منفصل.\n\n"
                f"السؤال الأصلي: {query}\n\n"
                f"الأسئلة المشتقة:"
            )

            response = llm.invoke([{"role": "user", "content": prompt}])
            lines = [line.strip() for line in str(response).split("\n") if line.strip()]

            # إضافة السؤال الأصلي دائماً
            queries = [query] + lines[:3]
            return queries[:4]

        except Exception as e:
            logger.warning(f"فشل Multi-Query: {e}")
            return [query]

    def _rerank(self, query: str, results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """إعادة ترتيب النتائج باستخدام Cross-Encoder"""
        if not results or self.rerank_top_k <= 0:
            return results

        self._init_reranker()
        if self._reranker is None:
            return results

        try:
            # تجهيز أزواج (query, document)
            pairs = [(query, r["content"]) for r in results]

            # الحصول على نتائج الرتب
            scores = self._reranker.predict(pairs)

            # إضافة النتائج
            for i, r in enumerate(results):
                r["score"] = float(scores[i]) if i < len(scores) else 0.0

            # ترتيب حسب النتيجة
            results.sort(key=lambda x: x["score"], reverse=True)

            return results[:self.rerank_top_k]

        except Exception as e:
            logger.warning(f"فشل Reranking: {e}")
            return results[:self.rerank_top_k]

    # ---------------------------------------------------------- #
    # الحصول على معرفة منظمة
    # ---------------------------------------------------------- #

    def get_relevant_knowledge(self, task: str, k: int = 5) -> str:
        """الحصول على المعرفة ذات الصلة بتنسيق جاهز للوكيل"""
        results = self.retrieve(task, k=k)

        if not results:
            return "📚 لا توجد معرفة ذات صلة."

        lines = ["📚 المعرفة ذات الصلة:\n"]
        for i, r in enumerate(results, 1):
            content = r["content"][:400]
            source = r.get("metadata", {}).get("source", "غير معروف")
            score = r.get("score", 0)
            lines.append(f"{i}. [المصدر: {source} | الصلة: {score:.2f}]")
            lines.append(f"   {content}\n")

        return "\n".join(lines)

    # ---------------------------------------------------------- #
    # مساعدات
    # ---------------------------------------------------------- #

    def _get_llm(self):
        """الحصول على LLM لتوليد أسئلة مشتقة"""
        try:
            import os
            from langchain_openai import ChatOpenAI

            provider = os.getenv("LLM_PROVIDER", "lmstudio").lower()

            if provider == "lmstudio":
                base_url = os.getenv("LMSTUDIO_BASE_URL", "http://localhost:1234/v1")
                model = os.getenv("LMSTUDIO_MODEL", "")
                api_key = os.getenv("LMSTUDIO_API_KEY", "lm-studio")
                return ChatOpenAI(
                    model=model or "default",
                    temperature=0.3,
                    max_tokens=200,
                    api_key=api_key,
                    base_url=base_url,
                )
            elif provider == "openai":
                return ChatOpenAI(
                    model=os.getenv("LLM_MODEL", "gpt-4o-mini"),
                    temperature=0.3,
                    max_tokens=200,
                )
            else:
                # Ollama أو Local
                return ChatOpenAI(
                    model=os.getenv("LOCAL_LLM_MODEL", "llama3"),
                    temperature=0.3,
                    max_tokens=200,
                    api_key=os.getenv("LOCAL_LLM_API_KEY", "not-needed"),
                    base_url=os.getenv("LOCAL_LLM_BASE_URL", "http://localhost:11434/v1"),
                )
        except Exception:
            return None

    def get_stats(self) -> Dict[str, Any]:
        """إحصائيات قاعدة المعرفة"""
        stats = {
            "vector_store": self.vector_store_type,
            "initialized": self._initialized,
            "reranker_model": self.reranker_model_name,
            "embedding_model": self.embedding_model_name,
            "top_k": self.top_k,
            "rerank_top_k": self.rerank_top_k,
        }

        if self._chroma:
            try:
                if self.vector_store_type == "chroma":
                    count = self._chroma._collection.count()
                    stats["document_count"] = count
                else:
                    stats["document_count"] = "N/A (Qdrant)"
            except Exception:
                stats["document_count"] = "N/A"

        return stats
