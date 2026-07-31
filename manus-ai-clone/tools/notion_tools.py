# ============================================================
# tools/notion_tools.py — أدوات تكامل Notion API
# ============================================================
"""
أدوات Notion:
- البحث في صفحات Notion
- إنشاء صفحات جديدة في قاعدة بيانات
- قراءة محتوى صفحة موجودة
- تحديث خصائص صفحة

المصدر المفتوح: notion-client (Notion SDK الرسمي للبايثون)
الرخصة: MIT
الرابط: https://github.com/ramnes/notion-sdk-py

المتطلبات:
- NOTION_TOKEN: توكن التكامل من https://www.notion.so/my-integrations
- صلاحيات الوصول للصفحات/القواعد المطلوبة
"""

from langchain_core.tools import tool
import json
import os
from typing import Optional
import logging
import os

logger = logging.getLogger(__name__)


def _get_notion_client():
    """إنشاء عميل Notion مع التحقق من التوكن."""
    token = os.getenv("NOTION_TOKEN", "")
    if not token:
        raise ValueError(
            "مطلوب تعيين NOTION_TOKEN في ملف .env.\n"
            "احصل على التوكن من: https://www.notion.so/my-integrations"
        )
    from notion_client import Client
    return Client(auth=token)


@tool
def notion_search(
    query: str,
    page_size: int = 10,
    filter_type: str = "",
) -> str:
    """
    البحث في مساحة عمل Notion.

    Args:
        query: نص البحث
        page_size: عدد النتائج (افتراضي 10، الحد الأقصى 100)
        filter_type: فلتر النوع (page/database). فارغ = الكل

    Returns:
        قائمة النتائج مع العناوين والروابط
    """
    try:
        client = _get_notion_client()

        params = {"query": query, "page_size": min(page_size, 100)}
        if filter_type in ("page", "database"):
            params["filter"] = {"property": "object", "value": filter_type}

        results = client.search(**params).get("results", [])

        if not results:
            return f"🔍 لا توجد نتائج للبحث عن: '{query}'"

        lines = [f"✅ نتائج البحث عن '{query}' ({len(results)} نتيجة):\n"]
        for item in results:
            obj_type = item.get("object", "unknown")
            obj_id = item.get("id", "")

            # استخراج العنوان
            title = ""
            if obj_type == "page":
                props = item.get("properties", {})
                for prop in props.values():
                    if prop.get("type") == "title":
                        title_arr = prop.get("title", [])
                        title = "".join(t.get("plain_text", "") for t in title_arr)
                        break
            elif obj_type == "database":
                title_arr = item.get("title", [])
                title = "".join(t.get("plain_text", "") for t in title_arr)

            url = item.get("url", "")
            icon = "📄" if obj_type == "page" else "🗂️"
            lines.append(f"{icon} {title or '(بدون عنوان)'}")
            lines.append(f"   النوع: {obj_type} | ID: {obj_id}")
            if url:
                lines.append(f"   الرابط: {url}")
            lines.append("")

        return "\n".join(lines)

    except ValueError as e:
        return f"❌ {str(e)}"
    except ImportError:
        return "❌ ثبّت: pip install notion-client"
    except Exception as e:
        logger.error(f"Notion search error: {e}")
        return f"❌ خطأ: {str(e)}"


@tool
def notion_create_page(
    database_id: str,
    title: str,
    content: str = "",
    properties_json: str = "",
) -> str:
    """
    إنشاء صفحة جديدة في قاعدة بيانات Notion.

    Args:
        database_id: معرّف قاعدة البيانات (من الرابط)
        title: عنوان الصفحة
        content: محتوى نصي للصفحة (اختياري)
        properties_json: خصائص إضافية بصيغة JSON (اختياري)

    Returns:
        تأكيد الإنشاء مع رابط الصفحة
    """
    try:
        client = _get_notion_client()
        import json

        # بناء خصائص الصفحة
        properties = {
            "title": {
                "title": [{"text": {"content": title}}]
            }
        }

        # دمج خصائص إضافية إن وُجدت
        if properties_json:
            try:
                extra = json.loads(properties_json)
                properties.update(extra)
            except json.JSONDecodeError:
                logger.warning("Invalid properties_json, ignoring.")

        # إنشاء الصفحة
        page = client.pages.create(
            parent={"database_id": database_id},
            properties=properties,
        )

        page_id = page.get("id", "")
        page_url = page.get("url", "")

        # إضافة محتوى نصي إن وُجد
        if content:
            blocks = []
            # تقسيم المحتوى إلى فقرات (كل فقرة حد أقصى 2000 حرف)
            for i in range(0, len(content), 2000):
                chunk = content[i:i + 2000]
                blocks.append({
                    "object": "block",
                    "type": "paragraph",
                    "paragraph": {
                        "rich_text": [{"type": "text", "text": {"content": chunk}}]
                    },
                })

            # إضافة الكتل (حد 100 لكل طلب)
            for i in range(0, len(blocks), 100):
                batch = blocks[i:i + 100]
                client.blocks.children.append(
                    block_id=page_id,
                    children=batch,
                )

        return (
            f"✅ تم إنشاء الصفحة بنجاح!\n"
            f"📄 العنوان: {title}\n"
            f"🆔 ID: {page_id}\n"
            f"🔗 الرابط: {page_url}"
        )

    except ValueError as e:
        return f"❌ {str(e)}"
    except ImportError:
        return "❌ ثبّت: pip install notion-client"
    except Exception as e:
        logger.error(f"Notion create page error: {e}")
        return f"❌ خطأ في إنشاء الصفحة: {str(e)}"


@tool
def notion_read_page(page_id: str) -> str:
    """
    قراءة محتوى صفحة Notion (الخصائص + الكتل النصية).

    Args:
        page_id: معرّف الصفحة (أو رابطها)

    Returns:
        محتوى الصفحة منسّق
    """
    try:
        client = _get_notion_client()

        # تنظيف المعرّف (إذا كان رابطًا)
        if "notion.so/" in page_id:
            page_id = page_id.split("notion.so/")[-1].split("?")[0].split("-")[-1]

        # جلب الصفحة
        page = client.pages.retrieve(page_id=page_id)

        # استخراج الخصائص
        lines = ["✅ محتوى صفحة Notion:\n"]
        props = page.get("properties", {})
        for prop_name, prop_data in props.items():
            prop_type = prop_data.get("type", "")
            value = ""
            if prop_type == "title":
                value = "".join(t.get("plain_text", "") for t in prop_data.get("title", []))
            elif prop_type == "rich_text":
                value = "".join(t.get("plain_text", "") for t in prop_data.get("rich_text", []))
            elif prop_type == "select":
                sel = prop_data.get("select")
                value = sel.get("name", "") if sel else ""
            elif prop_type == "multi_select":
                value = ", ".join(s.get("name", "") for s in prop_data.get("multi_select", []))
            elif prop_type == "date":
                d = prop_data.get("date")
                value = d.get("start", "") if d else ""
            elif prop_type == "checkbox":
                value = str(prop_data.get("checkbox", False))
            elif prop_type == "number":
                value = str(prop_data.get("number", ""))
            elif prop_type == "url":
                value = prop_data.get("url", "")
            elif prop_type == "email":
                value = prop_data.get("email", "")

            if value:
                lines.append(f"  📌 {prop_name}: {value}")

        # جلب الكتل (المحتوى)
        lines.append("\n📝 المحتوى:\n")
        blocks = client.blocks.children.list(block_id=page_id).get("results", [])

        for block in blocks:
            btype = block.get("type", "")
            text_parts = []
            for rt_key in ["text", "rich_text", "title", "caption"]:
                rt = block.get(btype, {}).get(rt_key, [])
                if rt:
                    text_parts.extend(t.get("plain_text", "") for t in rt)

            text = "".join(text_parts).strip()
            if text:
                prefix = {
                    "paragraph": "  ", "heading_1": "\n## ",
                    "heading_2": "\n### ", "heading_3": "\n#### ",
                    "bulleted_list_item": "  • ", "numbered_list_item": "  1. ",
                    "quote": "  > ", "code": "  ```\n  ", "callout": "  💡 ",
                    "to_do": "  ☐ ",
                }.get(btype, "  ")
                suffix = "\n```" if btype == "code" else ""
                lines.append(f"{prefix}{text}{suffix}")

        return "\n".join(lines)

    except ValueError as e:
        return f"❌ {str(e)}"
    except ImportError:
        return "❌ ثبّت: pip install notion-client"
    except Exception as e:
        logger.error(f"Notion read page error: {e}")
        return f"❌ خطأ في قراءة الصفحة: {str(e)}"


@tool
def notion_append_content(page_id: str, content: str) -> str:
    """
    إضافة محتوى نصي إلى نهاية صفحة Notion موجودة.

    Args:
        page_id: معرّف الصفحة
        content: النص المراد إضافته

    Returns:
        تأكيد الإضافة
    """
    try:
        client = _get_notion_client()

        # تنظيف المعرّف
        if "notion.so/" in page_id:
            page_id = page_id.split("notion.so/")[-1].split("?")[0].split("-")[-1]

        blocks = []
        for i in range(0, len(content), 2000):
            chunk = content[i:i + 2000]
            blocks.append({
                "object": "block",
                "type": "paragraph",
                "paragraph": {
                    "rich_text": [{"type": "text", "text": {"content": chunk}}]
                },
            })

        client.blocks.children.append(block_id=page_id, children=blocks)

        return (
            f"✅ تمت إضافة المحتوى إلى الصفحة!\n"
            f"📊 عدد الكتل المُضافة: {len(blocks)}\n"
            f"🆔 الصفحة: {page_id}"
        )

    except ValueError as e:
        return f"❌ {str(e)}"
    except ImportError:
        return "❌ ثبّت: pip install notion-client"
    except Exception as e:
        logger.error(f"Notion append error: {e}")
        return f"❌ خطأ: {str(e)}"


@tool
def notion_list_databases() -> str:
    """
    سرد جميع قواعد البيانات المتاحة في مساحة عمل Notion.

    Returns:
        قائمة بقواعد البيانات مع عناوينها ومعرّفاتها
    """
    try:
        client = _get_notion_client()
        results = client.search(
            filter={"property": "object", "value": "database"}
        ).get("results", [])

        if not results:
            return "🗂️ لا توجد قواعد بيانات متاحة."

        lines = [f"✅ قواعد بيانات Notion ({len(results)}):\n"]
        for db in results:
            title = "".join(t.get("plain_text", "") for t in db.get("title", []))
            db_id = db.get("id", "")
            url = db.get("url", "")
            lines.append(f"  🗂️ {title or '(بدون عنوان)'}")
            lines.append(f"     ID: {db_id}")
            if url:
                lines.append(f"     الرابط: {url}")
            lines.append("")

        return "\n".join(lines)

    except ValueError as e:
        return f"❌ {str(e)}"
    except ImportError:
        return "❌ ثبّت: pip install notion-client"
    except Exception as e:
        logger.error(f"Notion list databases error: {e}")
        return f"❌ خطأ: {str(e)}"


# تصدير قائمة الأدوات
NOTION_TOOLS = [
    notion_search,
    notion_create_page,
    notion_read_page,
    notion_append_content,
    notion_list_databases,
]
