# ============================================================
# tools/search_tools.py — أدوات البحث
# تحاكي أدوات Manus: info_search_web مع date_range filter
# ============================================================
"""أدوات البحث — تحاكي أداة البحث في Manus AI"""

import logging
from typing import Optional, List, Dict, Any
from langchain_core.tools import tool

logger = logging.getLogger(__name__)


@tool
def info_search_web(query: str, max_results: int = 5, date_range: str = "") -> str:
    """
    البحث على الويب باستخدام محركات البحث.
    استخدم 3-5 كلمات مفتاحية محددة للبحث.

    Args:
        query: استعلام البحث (3-5 كلمات مفتاحية)
        max_results: عدد النتائج المراد إرجاعها (افتراضي 5)
        date_range: نطاق زمني اختياري: "last_hour", "day", "week", "month", "year"

    Returns:
        نتائج البحث مع العناوين والروابط والمقتطفات
    """
    try:
        from duckduckgo_search import DDGS

        # تحديد النطاق الزمني
        timelimit = None
        if date_range == "last_hour":
            timelimit = "d"
        elif date_range == "day":
            timelimit = "d"
        elif date_range == "week":
            timelimit = "w"
        elif date_range == "month":
            timelimit = "m"
        elif date_range == "year":
            timelimit = "y"

        results_list = []
        with DDGS() as ddgs:
            results = ddgs.text(
                query,
                max_results=max_results,
                timelimit=timelimit
            )
            for r in results:
                results_list.append(r)

        if not results_list:
            return f"🔍 لم يتم العثور على نتائج للبحث: '{query}'"

        output_lines = [f"🔍 نتائج البحث عن '{query}' ({len(results_list)} نتيجة):\n"]
        for i, r in enumerate(results_list, 1):
            title = r.get('title', 'بدون عنوان')
            url = r.get('href', r.get('link', 'بدون رابط'))
            body = r.get('body', r.get('snippet', ''))
            output_lines.append(f"{i}. {title}")
            output_lines.append(f"   🔗 {url}")
            output_lines.append(f"   📝 {body[:200]}\n")

        return '\n'.join(output_lines)

    except ImportError:
        return "❌ duckduckgo_search غير مثبت. قم بتشغيل: pip install duckduckgo-search"
    except Exception as e:
        return f"❌ خطأ في البحث: {e}"


@tool
def info_search_news(query: str, max_results: int = 5) -> str:
    """
    البحث عن الأخبار الحالية.

    Args:
        query: استعلام البحث
        max_results: عدد النتائج

    Returns:
        نتائج الأخبار
    """
    try:
        from duckduckgo_search import DDGS

        results_list = []
        with DDGS() as ddgs:
            results = ddgs.news(query, max_results=max_results)
            for r in results:
                results_list.append(r)

        if not results_list:
            return f"📰 لم يتم العثور على أخبار للبحث: '{query}'"

        output_lines = [f"📰 نتائج الأخبار عن '{query}' ({len(results_list)} نتيجة):\n"]
        for i, r in enumerate(results_list, 1):
            title = r.get('title', 'بدون عنوان')
            url = r.get('url', 'بدون رابط')
            body = r.get('body', '')
            date = r.get('date', '')
            source = r.get('source', '')
            output_lines.append(f"{i}. {title}")
            output_lines.append(f"   📅 {date} | 📢 {source}")
            output_lines.append(f"   🔗 {url}")
            output_lines.append(f"   📝 {body[:200]}\n")

        return '\n'.join(output_lines)

    except Exception as e:
        return f"❌ خطأ في البحث عن الأخبار: {e}"


@tool
def scrape_webpage(url: str) -> str:
    """
    استخراج المحتوى النصي من صفحة ويب.

    Args:
        url: رابط الصفحة المراد استخراج محتواها

    Returns:
        المحتوى النصي للصفحة
    """
    try:
        import httpx
        from bs4 import BeautifulSoup

        headers = {
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"
        }

        with httpx.Client(follow_redirects=True, timeout=30) as client:
            response = client.get(url, headers=headers)
            response.raise_for_status()

        soup = BeautifulSoup(response.text, 'html.parser')

        # إزالة السكربتات والأنماط
        for script in soup(["script", "style", "nav", "footer", "header"]):
            script.decompose()

        # استخراج النص
        text = soup.get_text(separator='\n', strip=True)

        # تقليل النص
        if len(text) > 10000:
            text = text[:10000] + "\n... [تم اقتطاع النص]"

        title = soup.title.string if soup.title else "بدون عنوان"
        return f"📄 {title}\n🔗 {url}\n\n{text}"

    except Exception as e:
        return f"❌ خطأ في استخراج المحتوى: {e}"


# قائمة كل أدوات البحث
SEARCH_TOOLS = [info_search_web, info_search_news, scrape_webpage]
