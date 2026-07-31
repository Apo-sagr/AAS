# ============================================================
# modules/deep_research.py — وحدة البحث العميق (GPT Researcher)
# ============================================================
"""
وحدة البحث العميق المتكاملة:
- تكامل مع GPT Researcher مفتوح المصدر
- بحث متعدد المصادر وتوليد تقارير شاملة
- دعم أنواع تقارير متعددة (بحثي/موجز/تفصيلي)
- استخراج المصادر والاستشهادات تلقائيًا

المصدر المفتوح: GPT Researcher
الرخصة: Apache 2.0
الرابط: https://github.com/assafelovic/gpt-researcher

الميزات:
- بحث تكراري (iterative research) مع تنقيح تلقائي
- توليد تقارير بمصادر موثّقة
- دعم محركات بحث متعددة (DuckDuckGo, Tavily, Searx)
- خلاصات ذكية للصفحات المكتشفة
"""

import logging
import os
from typing import Optional, List, Dict, Any

logger = logging.getLogger(__name__)


class DeepResearchModule:
    """
    وحدة البحث العميق المتكاملة.
    توفّر واجهة موحّدة لإجراء أبحاث متعمقة عبر الويب.
    """

    def __init__(self, llm_url: str = "", search_engine: str = "duckduckgo"):
        """
        تهيئة وحدة البحث العميق.

        Args:
            llm_url: عنوان خادم LLM (افتراضي من البيئة)
            search_engine: محرك البحث (duckduckgo/tavily/searx)
        """
        self.llm_url = llm_url or os.getenv("LM_STUDIO_URL", "http://localhost:1234/v1")
        self.search_engine = search_engine
        self._researcher = None
        logger.info(f"DeepResearchModule initialized with {search_engine}")

    def _get_researcher(self):
        """تهيئة GPT Researcher (lazy loading)."""
        if self._researcher is not None:
            return self._researcher

        try:
            from gpt_researcher import GPTResearcher
            self._researcher = GPTResearcher
            return self._researcher
        except ImportError:
            logger.warning("gpt_researcher not installed, using fallback")
            return None

    async def research(
        self,
        query: str,
        report_type: str = "research_report",
        tone: str = "objective",
        max_sources: int = 10,
        language: str = "ar",
    ) -> Dict[str, Any]:
        """
        إجراء بحث عميق وإنتاج تقرير.

        Args:
            query: موضوع البحث
            report_type: نوع التقرير (research_report/summary_report/
                         detailed_report/resources_report)
            tone: النبرة (objective/formal/analytical/informative)
            max_sources: الحد الأقصى للمصادر
            language: لغة التقرير

        Returns:
            قاموس يحتوي: {content, sources, costs, images}
        """
        ResearcherClass = self._get_researcher()

        if ResearcherClass is not None:
            try:
                researcher = ResearcherClass(
                    query=query,
                    report_type=report_type,
                    tone=tone,
                    language=language,
                )
                report = await researcher.research()

                return {
                    "content": report,
                    "sources": researcher.get_source_urls(),
                    "costs": researcher.get_costs(),
                    "images": researcher.get_similar_images(),
                    "engine": "gpt_researcher",
                }
            except Exception as e:
                logger.error(f"GPT Researcher failed: {e}")
                # الانتقال للطريقة البديلة

        # طريقة بديلة: بحث مخصّص
        return await self._fallback_research(query, max_sources, language)

    async def _fallback_research(
        self,
        query: str,
        max_sources: int,
        language: str,
    ) -> Dict[str, Any]:
        """بحث بديل عند عدم توفّر GPT Researcher."""
        import httpx

        # 1. البحث عبر DuckDuckGo أو Tavily
        sources = []
        search_results = []

        try:
            from duckduckgo_search import DDGS
            with DDGS() as ddgs:
                for r in ddgs.text(query, max_results=max_sources):
                    search_results.append({
                        "title": r.get("title", ""),
                        "url": r.get("href", ""),
                        "snippet": r.get("body", ""),
                    })
                    sources.append(r.get("href", ""))
        except Exception as e:
            logger.warning(f"DuckDuckGo search failed: {e}")

        # 2. استخراج المحتوى من أهم المصادر
        contents = []
        for result in search_results[:5]:
            url = result.get("url", "")
            if url:
                try:
                    resp = httpx.get(url, timeout=15, follow_redirects=True)
                    # استخراج النص البسيط
                    from bs4 import BeautifulSoup
                    soup = BeautifulSoup(resp.text, "html.parser")
                    text = soup.get_text(separator=" ", strip=True)[:3000]
                    contents.append({"url": url, "title": result["title"], "content": text})
                except Exception:
                    contents.append({"url": url, "title": result["title"], "content": result.get("snippet", "")})

        # 3. توليد التقرير عبر LLM
        combined_content = "\n\n---\n\n".join(
            f"المصدر: {c['title']}\n{c['content']}" for c in contents
        )[:8000]

        report_prompt = (
            f"بناءً على المصادر التالية، اكتب تقريرًا بحثيًا شاملًا حول: '{query}'\n"
            f"اكتب التقرير باللغة {language} مع استشهاد المصادر.\n\n"
            f"المصادر:\n{combined_content}"
        )

        report_content = ""
        try:
            response = httpx.post(
                f"{self.llm_url}/chat/completions",
                json={
                    "model": os.getenv("LM_STUDIO_MODEL", "local-model"),
                    "messages": [{"role": "user", "content": report_prompt}],
                    "temperature": 0.3,
                    "max_tokens": 3000,
                },
                timeout=180,
            )
            response.raise_for_status()
            report_content = response.json()["choices"][0]["message"]["content"]
        except Exception as e:
            logger.error(f"LLM report generation failed: {e}")
            report_content = f"⚠️ تعذّر توليد التقرير. المصادر المكتشفة:\n" + "\n".join(sources)

        return {
            "content": report_content,
            "sources": sources,
            "costs": 0,
            "images": [],
            "engine": "fallback",
            "search_results": search_results,
        }

    def get_detailed_subqueries(self, query: str) -> List[str]:
        """
        توليد استعلامات فرعية للبحث المتعدد الجوانب.

        Args:
            query: الاستعلام الرئيسي

        Returns:
            قائمة بالاستعلامات الفرعية
        """
        import httpx

        prompt = (
            f"حلّل الاستعلام التالي وولّد 4-6 استعلامات فرعية تغطي جوانب مختلفة:\n"
            f"الاستعلام: {query}\n"
            "أعد الاستعلامات فقط، كل واحد في سطر."
        )

        try:
            response = httpx.post(
                f"{self.llm_url}/chat/completions",
                json={
                    "model": os.getenv("LM_STUDIO_MODEL", "local-model"),
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.5,
                    "max_tokens": 500,
                },
                timeout=60,
            )
            response.raise_for_status()
            text = response.json()["choices"][0]["message"]["content"]
            subqueries = [line.strip().lstrip("0123456789.-) ") for line in text.split("\n") if line.strip()]
            return subqueries[:6]
        except Exception as e:
            logger.error(f"Subquery generation failed: {e}")
            return [query]


# نسخة افتراضية (Singleton)
_default_instance: Optional[DeepResearchModule] = None


def get_deep_research_module() -> DeepResearchModule:
    """الحصول على نسخة افتراضية من وحدة البحث العميق."""
    global _default_instance
    if _default_instance is None:
        _default_instance = DeepResearchModule()
    return _default_instance


__all__ = [
    "DeepResearchModule",
    "get_deep_research_module",
]
