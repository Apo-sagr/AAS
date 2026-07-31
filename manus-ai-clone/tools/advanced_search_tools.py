# ============================================================
# tools/advanced_search_tools.py — أدوات البحث المتقدم
# ============================================================
"""
أدوات البحث المتقدم للوكيل الذكي:
- SearXNG: محرك بحث ميتا مفتوح المصدر (274 خدمة)
- Firecrawl: استخراج محتوى صفحات ويب وتحويلها لـ Markdown
- Brave Search API: بحث ويب سريع ومستقل
"""

from langchain_core.tools import tool
from typing import Optional
import logging
import os

logger = logging.getLogger(__name__)


@tool
def searx_search(query: str, max_results: int = 10, categories: str = "general") -> str:
    """
    البحث على الويب باستخدام SearXNG (محرك بحث ميتا مفتوح المصدر).
    يجمع النتائج من أكثر من 274 محرك بحث مع حماية الخصوصية التامة.

    Args:
        query: استعلام البحث (3-5 كلمات مفتاحية)
        max_results: عدد النتائج (افتراضي 10)
        categories: فئة البحث: "general", "news", "images", "videos", "science", "files"

    Returns:
        نتائج البحث مع العناوين والروابط والمقتطفات
    """
    try:
        import httpx

        # العنوان الافتراضي لـ SearXNG (يمكن تغييره عبر متغير البيئة)
        base_url = os.getenv("SEARXNG_URL", "http://localhost:8888")
        search_url = f"{base_url.rstrip('/')}/search"

        params = {
            "q": query,
            "format": "json",
            "categories": categories,
            "pageno": 1,
        }

        headers = {
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"
        }

        with httpx.Client(timeout=30, follow_redirects=True) as client:
            response = client.get(search_url, params=params, headers=headers)
            response.raise_for_status()

        data = response.json()
        results = data.get("results", [])

        if not results:
            return f"🔍 لم يتم العثور على نتائج عبر SearXNG للبحث: '{query}'"

        output_lines = [f"🔍 نتائج SearXNG عن '{query}' ({len(results)} نتيجة):\n"]
        for i, r in enumerate(results[:max_results], 1):
            title = r.get("title", "بدون عنوان")
            url = r.get("url", "")
            content = r.get("content", "")[:300]
            engine = r.get("engine", "")
            output_lines.append(f"{i}. {title}")
            output_lines.append(f"   🔗 {url}")
            output_lines.append(f"   🔧 المحرك: {engine}")
            output_lines.append(f"   📝 {content}\n")

        return '\n'.join(output_lines)

    except httpx.ConnectError:
        return (
            "❌ لا يمكن الاتصال بـ SearXNG. تأكد من تشغيله:\n"
            "  docker run -d -p 8888:8080 searxng/searxng\n"
            "  أو قم بتعيين SEARXNG_URL في ملف .env"
        )
    except Exception as e:
        return f"❌ خطأ في SearXNG: {e}"


@tool
def firecrawl_scrape(url: str, formats: str = "markdown") -> str:
    """
    استخراج محتوى صفحة ويب وتحويلها إلى Markdown باستخدام Firecrawl.
    يحول أي صفحة ويب إلى Markdown نظيف مناسب للوكيل.

    Args:
        url: رابط الصفحة المراد استخراج محتواها
        formats: صيغة الإخراج: "markdown", "html", "text", "rawHtml"

    Returns:
        محتوى الصفحة بصيغة Markdown نظيفة
    """
    try:
        import httpx

        api_key = os.getenv("FIRECRAWL_API_KEY", "")
        if not api_key:
            return "❌ مطلوب FIRECRAWL_API_KEY في ملف .env\nاحصل عليه من: https://www.firecrawl.dev/"

        firecrawl_url = os.getenv("FIRECRAWL_URL", "https://api.firecrawl.dev/v1/scrape")

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }

        data = {
            "url": url,
            "formats": [formats],
            "onlyMainContent": True,
        }

        with httpx.Client(timeout=60, follow_redirects=True) as client:
            response = client.post(firecrawl_url, json=data, headers=headers)
            response.raise_for_status()

        result = response.json()
        success = result.get("success", False)

        if not success:
            return f"❌ فشل في استخراج محتوى {url}"

        scrape_data = result.get("data", {})
        content = scrape_data.get(formats, scrape_data.get("markdown", ""))

        if not content:
            return f"⚠️ لم يتم العثور على محتوى في {url}"

        title = scrape_data.get("metadata", {}).get("title", "بدون عنوان")
        output = f"📄 {title}\n🔗 {url}\n\n{content}"

        # حد أقصى للحجم
        if len(output) > 15000:
            output = output[:15000] + "\n... [تم اقتطاع النص - المحتوى طويل]"

        return output

    except Exception as e:
        return f"❌ خطأ في Firecrawl: {e}"


@tool
def brave_search(query: str, max_results: int = 10, country: str = "US") -> str:
    """
    البحث على الويب باستخدام Brave Search API.
    بحث مستقل عن أي محرك آخر مع نتائج عالية الجودة.

    Args:
        query: استعلام البحث
        max_results: عدد النتائج (1-20)
        country: رمز الدولة: "US", "GB", "SA", "EG", "AE"

    Returns:
        نتائج البحث مع العناوين والروابط والوصف
    """
    try:
        import httpx

        api_key = os.getenv("BRAVE_API_KEY", "")
        if not api_key:
            return (
                "❌ مطلوب BRAVE_API_KEY في ملف .env\n"
                "احصل عليه مجاناً (2000 طلب/شهر) من: https://brave.com/search/api/"
            )

        url = "https://api.search.brave.com/res/v1/web/search"
        params = {
            "q": query,
            "count": min(max_results, 20),
            "country": country,
        }

        headers = {
            "Accept": "application/json",
            "Accept-Encoding": "gzip",
            "X-Subscription-Token": api_key
        }

        with httpx.Client(timeout=30, follow_redirects=True) as client:
            response = client.get(url, params=params, headers=headers)
            response.raise_for_status()

        data = response.json()
        results = data.get("web", {}).get("results", [])

        if not results:
            return f"🔍 لم يتم العثور على نتائج عبر Brave للبحث: '{query}'"

        output_lines = [f"🔍 نتائج Brave Search عن '{query}' ({len(results)} نتيجة):\n"]
        for i, r in enumerate(results[:max_results], 1):
            title = r.get("title", "بدون عنوان")
            url = r.get("url", "")
            description = r.get("description", "")[:300]
            age = r.get("age", "")
            output_lines.append(f"{i}. {title}")
            output_lines.append(f"   🔗 {url}")
            if age:
                output_lines.append(f"   📅 {age}")
            output_lines.append(f"   📝 {description}\n")

        return '\n'.join(output_lines)

    except Exception as e:
        return f"❌ خطأ في Brave Search: {e}"


# قائمة كل أدوات البحث المتقدم
ADVANCED_SEARCH_TOOLS = [searx_search, firecrawl_scrape, brave_search]
