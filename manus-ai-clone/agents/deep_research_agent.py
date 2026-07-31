# ============================================================
# agents/deep_research_agent.py — وكيل البحث العميق
# ============================================================
"""
وكيل البحث العميق (Deep Research Agent)
=======================================
يقوم ببحث شامل ومتعمق حول موضوع معين عبر:
1. توليد أسئلة فرعية متعددة
2. البحث عبر محركات متعددة (SearXNG, Brave, DuckDuckGo, Tavily)
3. استخراج محتوى الصفحات الرئيسية (Firecrawl)
4. تجميع وتنظيم النتائج في تقرير شامل
5. دعم البحث باللغة العربية والإنجليزية
"""

from __future__ import annotations
import logging
import os
import json
from typing import List, Dict, Any, Optional
from datetime import datetime
from .base_agent import BaseAgent

logger = logging.getLogger(__name__)


class DeepResearchAgent(BaseAgent):
    """
    وكيل البحث العميق
    -----------------
    يبحث في موضوع معين بشكل شامل عبر مصادر متعددة
    ويُنتج تقريراً منظّماً يتضمن:
    - ملخص تنفيذي
    - نتائج البحث
    - المصادر
    - تحليل نقدي
    """

    def __init__(
        self,
        model_name: Optional[str] = None,
        base_url: Optional[str] = None,
        api_key: Optional[str] = None,
        temperature: float = 0.3,
        max_tokens: int = 4000,
        provider: str = "",
    ):
        super().__init__(model_name, base_url, api_key, temperature, max_tokens, provider)
        self.name = "DeepResearchAgent"
        self.description = "وكيل البحث العميق — يقوم ببحث شامل ومتعمق في أي موضوع"
        self.max_sub_queries = 5
        self.max_pages_per_query = 3

    def run(self, topic: str, depth: str = "comprehensive") -> Dict[str, Any]:
        """
        تشغيل البحث العميق.

        Args:
            topic: الموضوع المراد البحث عنه
            depth: عمق البحث: "basic", "standard", "comprehensive"

        Returns:
            تقرير البحث الشامل
        """
        logger.info(f"🔬 بدء البحث العميق: {topic}")

        # تحديد العمق
        depth_settings = {
            "basic": {"sub_queries": 2, "pages": 2, "sources": 2},
            "standard": {"sub_queries": 4, "pages": 3, "sources": 3},
            "comprehensive": {"sub_queries": 5, "pages": 3, "sources": 3},
        }
        settings = depth_settings.get(depth, depth_settings["comprehensive"])

        # الخطوة 1: توليد أسئلة فرعية
        sub_queries = self._generate_sub_queries(topic, settings["sub_queries"])

        # الخطوة 2: البحث عبر مصادر متعددة
        all_results = []
        for query in sub_queries:
            results = self._search_multiple_sources(query, settings["sources"])
            all_results.extend(results)

        # الخطوة 3: استخراج محتوى الصفحات الرئيسية
        enriched_content = []
        for result in all_results[:self.max_pages_per_query * len(sub_queries)]:
            if result.get("url"):
                content = self._scrape_page(result["url"])
                if content:
                    enriched_content.append({
                        "url": result["url"],
                        "title": result.get("title", ""),
                        "content": content,
                    })

        # الخطوة 4: تجميع التقرير
        report = self._compile_report(topic, sub_queries, all_results, enriched_content)

        return {
            "agent": self.name,
            "topic": topic,
            "depth": depth,
            "sub_queries": sub_queries,
            "total_sources": len(all_results),
            "enriched_pages": len(enriched_content),
            "report": report,
            "timestamp": datetime.now().isoformat(),
            "is_complete": True,
        }

    def _generate_sub_queries(self, topic: str, count: int) -> List[str]:
        """توليد أسئلة فرعية للبحث"""
        try:
            prompt = (
                f"أنت باحث محترف. بناءً على الموضوع التالي، ولّد {count} أسئلة بحثية فرعية "
                f"تغطي جوانب مختلفة من الموضوع. اكتب كل سؤال في سطر منفصل.\n\n"
                f"الموضوع: {topic}\n\n"
                f"الأسئلة الفرعية:"
            )

            response = self._invoke_llm(prompt, max_tokens=500)
            lines = [line.strip() for line in response.split("\n") if line.strip() and len(line.strip()) > 5]

            # تنظيف: إزالة الأرقام والنقاط في البداية
            cleaned = []
            for line in lines:
                # إزالة البادئات مثل "1." أو "1)"
                line = line.lstrip("0123456789.-) ")
                if line:
                    cleaned.append(line)

            return cleaned[:count]

        except Exception as e:
            logger.warning(f"فشل توليد أسئلة فرعية: {e}")
            return [topic]

    def _search_multiple_sources(self, query: str, num_sources: int) -> List[Dict[str, Any]]:
        """البحث عبر مصادر متعددة"""
        results = []

        # 1. DuckDuckGo (الافتراضي)
        try:
            duckduckgo_results = self._search_duckduckgo(query)
            results.extend(duckduckgo_results)
        except Exception as e:
            logger.warning(f"فشل DuckDuckGo: {e}")

        # 2. SearXNG (إن كان متاحاً)
        if num_sources >= 2:
            try:
                searx_results = self._search_searxng(query)
                results.extend(searx_results)
            except Exception as e:
                logger.debug(f"SearXNG غير متاح: {e}")

        # 3. Brave Search (إن كان متاحاً)
        if num_sources >= 3:
            try:
                brave_results = self._search_brave(query)
                results.extend(brave_results)
            except Exception as e:
                logger.debug(f"Brave غير متاح: {e}")

        return results

    def _search_duckduckgo(self, query: str) -> List[Dict[str, Any]]:
        """البحث عبر DuckDuckGo"""
        try:
            from duckduckgo_search import DDGS
            results = []
            with DDGS() as ddgs:
                for r in ddgs.text(query, max_results=5):
                    results.append({
                        "title": r.get("title", ""),
                        "url": r.get("href", r.get("link", "")),
                        "snippet": r.get("body", r.get("snippet", "")),
                        "source": "DuckDuckGo",
                    })
            return results
        except Exception:
            return []

    def _search_searxng(self, query: str) -> List[Dict[str, Any]]:
        """البحث عبر SearXNG"""
        import httpx

        base_url = os.getenv("SEARXNG_URL", "http://localhost:8888")
        params = {"q": query, "format": "json", "pageno": 1}
        headers = {"User-Agent": "ManusAI-Clone/1.0"}

        with httpx.Client(timeout=30, follow_redirects=True) as client:
            response = client.get(f"{base_url}/search", params=params, headers=headers)
            response.raise_for_status()

        data = response.json()
        results = []
        for r in data.get("results", [])[:5]:
            results.append({
                "title": r.get("title", ""),
                "url": r.get("url", ""),
                "snippet": r.get("content", ""),
                "source": f"SearXNG/{r.get('engine', '')}",
            })
        return results

    def _search_brave(self, query: str) -> List[Dict[str, Any]]:
        """البحث عبر Brave Search"""
        import httpx

        api_key = os.getenv("BRAVE_API_KEY", "")
        if not api_key:
            return []

        params = {"q": query, "count": 5, "country": "US"}
        headers = {
            "Accept": "application/json",
            "X-Subscription-Token": api_key,
        }

        with httpx.Client(timeout=30) as client:
            response = client.get(
                "https://api.search.brave.com/res/v1/web/search",
                params=params,
                headers=headers,
            )
            response.raise_for_status()

        data = response.json()
        results = []
        for r in data.get("web", {}).get("results", []):
            results.append({
                "title": r.get("title", ""),
                "url": r.get("url", ""),
                "snippet": r.get("description", ""),
                "source": "Brave",
            })
        return results

    def _scrape_page(self, url: str) -> str:
        """استخراج محتوى صفحة ويب"""
        try:
            import httpx
            from bs4 import BeautifulSoup

            headers = {
                "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"
            }

            with httpx.Client(follow_redirects=True, timeout=30) as client:
                response = client.get(url, headers=headers)
                response.raise_for_status()

            soup = BeautifulSoup(response.text, "html.parser")
            for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
                tag.decompose()

            text = soup.get_text(separator="\n", strip=True)
            if len(text) > 5000:
                text = text[:5000] + "..."
            return text

        except Exception as e:
            logger.debug(f"فشل استخراج {url}: {e}")
            return ""

    def _compile_report(
        self,
        topic: str,
        sub_queries: List[str],
        results: List[Dict[str, Any]],
        enriched_content: List[Dict[str, Any]],
    ) -> str:
        """تجميع تقرير البحث"""
        try:
            # تجهيز البيانات للـ LLM
            results_summary = "\n".join([
                f"- [{r.get('source', '')}] {r.get('title', '')}: {r.get('snippet', '')[:200]}"
                for r in results[:15]
            ])

            enriched_summary = "\n\n".join([
                f"### {e.get('title', '')} ({e.get('url', '')})\n{e.get('content', '')[:2000]}"
                for e in enriched_content[:5]
            ])

            prompt = (
                f"أنت باحث محترف. اكتب تقرير بحث شامل عن الموضوع: '{topic}'\n\n"
                f"الأسئلة الفرعية التي تم البحث عنها:\n"
                + "\n".join(f"- {q}" for q in sub_queries) +
                f"\n\nنتائج البحث:\n{results_summary}\n"
                f"\nالمحتوى التفصيلي:\n{enriched_summary}\n\n"
                f"اكتب التقرير باللغة العربية بتنسيق:\n"
                f"1. ملخص تنفيذي (3-5 جمل)\n"
                f"2. النقاط الرئيسية\n"
                f"3. التحليل والتوصيات\n"
                f"4. المصادر"
            )

            report = self._invoke_llm(prompt, max_tokens=3000)
            return report

        except Exception as e:
            logger.error(f"فشل تجميع التقرير: {e}")
            # تقرير أساسي
            lines = [
                f"# تقرير البحث: {topic}",
                f"",
                f"تم البحث عن {len(sub_queries)} أسئلة فرعية:",
            ]
            for q in sub_queries:
                lines.append(f"- {q}")
            lines.append(f"\nتم العثور على {len(results)} مصدر.")
            return "\n".join(lines)
