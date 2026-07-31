# ============================================================
# tools/browser_tools.py — أدوات المتصفح
# تحاكي أدوات Manus: browser_view, browser_navigate, browser_restart,
# browser_click, browser_input, browser_move_mouse, browser_press_key,
# browser_select_option, browser_scroll_up, browser_scroll_down,
# browser_console_exec, browser_console_view
# ============================================================
"""أدوات المتصفح — تحاكي أدوات Manus AI للمتصفح (12 أداة)"""

import asyncio
import base64
import logging
from typing import Optional, Dict, Any
from pathlib import Path
from langchain_core.tools import tool

logger = logging.getLogger(__name__)

# المتصفح العام
_browser = None
_page = None


async def _get_browser_and_page():
    """الحصول على المتصفح والصفحة الحاليين"""
    global _browser, _page
    if _browser is None:
        from playwright.async_api import async_playwright
        pw = await async_playwright().start()
        _browser = await pw.chromium.launch(headless=True)
        _page = await _browser.new_page()
        await _page.set_viewport_size({"width": 1280, "height": 720})
    return _browser, _page


def _run_async(coro):
    """تشغيل كوروتين async بشكل متزامن"""
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            # إنشاء loop جديد
            import threading
            result = None
            def run():
                nonlocal result
                new_loop = asyncio.new_event_loop()
                result = new_loop.run_until_complete(coro)
                new_loop.close()
            t = threading.Thread(target=run)
            t.start()
            t.join()
            return result
    except RuntimeError:
        pass
    return asyncio.run(coro)


@tool
def browser_navigate(url: str) -> str:
    """
    الانتقال إلى عنوان URL في المتصفح.

    Args:
        url: العنوان المراد الانتقال إليه

    Returns:
        حالة الصفحة الحالية
    """
    async def _navigate():
        browser, page = await _get_browser_and_page()
        response = await page.goto(url, wait_until="networkidle", timeout=30000)
        title = await page.title()
        url_final = page.url
        status = response.status if response else "unknown"
        return f"🌐 تم الانتقال إلى: {url_final}\n📄 العنوان: {title}\n📊 الحالة: {status}"

    return _run_async(_navigate())


@tool
def browser_view() -> str:
    """
    عرض حالة الصفحة الحالية في المتصفح.
    يرجع العناصر التفاعلية واضغط لقطة شاشة.

    Returns:
        وصف الصفحة والعناصر التفاعلية
    """
    async def _view():
        browser, page = await _get_browser_and_page()
        title = await page.title()
        url = page.url

        # استخراج العناصر التفاعلية
        elements = await page.evaluate("""() => {
            const items = [];
            const selectors = 'a, button, input, select, textarea, [role="button"], [onclick]';
            document.querySelectorAll(selectors).forEach((el, i) => {
                if (i < 50) {
                    const rect = el.getBoundingClientRect();
                    if (rect.width > 0 && rect.height > 0) {
                        items.push({
                            index: i,
                            tag: el.tagName.toLowerCase(),
                            text: (el.innerText || el.placeholder || el.value || '').substring(0, 100),
                            type: el.type || '',
                            href: el.href || ''
                        });
                    }
                }
            });
            return items;
        }""")

        elements_str = ""
        for el in elements:
            text_preview = el['text'][:50] if el['text'] else ""
            type_info = f" [type={el['type']}]" if el.get('type') else ""
            href_info = f" [href={el['href']}]" if el.get('href') else ""
            elements_str += f"  [{el['index']}] <{el['tag']}>{type_info}{href_info} {text_preview}\n"

        # لقطة شاشة
        screenshot_path = "/tmp/manus_browser_screenshot.png"
        await page.screenshot(path=screenshot_path, full_page=False)

        return (f"🌐 الصفحة الحالية: {url}\n📄 العنوان: {title}\n\n"
                f"📋 العناصر التفاعلية ({len(elements)} عنصر):\n{elements_str}\n"
                f"📸 لقطة شاشة: {screenshot_path}")

    return _run_async(_view())


@tool
def browser_click(selector: str) -> str:
    """
    النقر على عنصر في الصفحة.

    Args:
        selector: محدد العنصر (index [N] أو CSS selector)

    Returns:
        نتيجة النقر
    """
    async def _click():
        browser, page = await _get_browser_and_page()

        # إذا كان المحدد رقمي [N]
        if selector.startswith("[") and selector.endswith("]"):
            index = int(selector.strip("[]"))
            elements = await page.evaluate("""(i) => {
                const selectors = 'a, button, input, select, textarea, [role="button"], [onclick]';
                const els = [...document.querySelectorAll(selectors)].filter(el => {
                    const r = el.getBoundingClientRect();
                    return r.width > 0 && r.height > 0;
                });
                return els.length > i ? true : false;
            }""", index)

            if elements:
                await page.evaluate("""(i) => {
                    const selectors = 'a, button, input, select, textarea, [role="button"], [onclick]';
                    const els = [...document.querySelectorAll(selectors)].filter(el => {
                        const r = el.getBoundingClientRect();
                        return r.width > 0 && r.height > 0;
                    });
                    if (els[i]) els[i].click();
                }""", index)
                return f"✅ تم النقر على العنصر [{index}]"
            else:
                return f"❌ العنصر [{index}] غير موجود"
        else:
            # CSS selector
            try:
                await page.click(selector, timeout=10000)
                return f"✅ تم النقر على العنصر: {selector}"
            except Exception as e:
                return f"❌ فشل النقر: {e}"

    return _run_async(_click())


@tool
def browser_input(selector: str, text: str = "", press_enter: bool = False) -> str:
    """
    إدخال نص في حقل في الصفحة.

    Args:
        selector: محدد العنصر ([N] أو CSS selector)
        text: النص المراد إدخاله
        press_enter: الضغط على Enter بعد الإدخال

    Returns:
        نتيجة الإدخال
    """
    async def _input():
        browser, page = await _get_browser_and_page()
        try:
            # مسح الحقل ثم الكتابة
            if selector.startswith("[") and selector.endswith("]"):
                index = int(selector.strip("[]"))
                elements = await page.evaluate("""(i) => {
                    const selectors = 'input, textarea';
                    const els = [...document.querySelectorAll(selectors)].filter(el => {
                        const r = el.getBoundingClientRect();
                        return r.width > 0 && r.height > 0;
                    });
                    return els.length > i;
                }""", index)
                if elements:
                    await page.evaluate(f"""() => {{
                        const selectors = 'input, textarea';
                        const els = [...document.querySelectorAll(selectors)].filter(el => {{
                            const r = el.getBoundingClientRect();
                            return r.width > 0 && r.height > 0;
                        }});
                        if (els[{index}]) {{
                            els[{index}].value = '';
                            els[{index}].focus();
                        }}
                    }}""")
                    # كتابة الحرف تلو الآخر
                    for char in text:
                        await page.keyboard.type(char)
                    if press_enter:
                        await page.keyboard.press("Enter")
                    return f"✅ تم إدخال النص في العنصر [{selector}]"
                else:
                    return f"❌ الحقل [{selector}] غير موجود"
            else:
                await page.fill(selector, text)
                if press_enter:
                    await page.press(selector, "Enter")
                return f"✅ تم إدخال النص في {selector}"
        except Exception as e:
            return f"❌ فشل الإدخال: {e}"

    return _run_async(_input())


@tool
def browser_press_key(key: str) -> str:
    """
    الضغط على مفتاح في لوحة المفاتيح.

    Args:
        key: اسم المفتاح (Enter, Tab, Escape, ArrowDown, etc.)

    Returns:
        رسالة تأكيد
    """
    async def _press():
        browser, page = await _get_browser_and_page()
        await page.keyboard.press(key)
        return f"✅ تم الضغط على المفتاح: {key}"

    return _run_async(_press())


@tool
def browser_scroll(direction: str = "down", amount: int = 500) -> str:
    """
    التمرير في الصفحة لأعلى أو أسفل.

    Args:
        direction: اتجاه التمرير ("up" أو "down")
        amount: عدد البكسلات للتمرير

    Returns:
        رسالة تأكيد
    """
    async def _scroll():
        browser, page = await _get_browser_and_page()
        if direction == "down":
            await page.mouse.wheel(0, amount)
        else:
            await page.mouse.wheel(0, -amount)
        return f"✅ تم التمرير {direction} بمقدار {amount} بكسل"

    return _run_async(_scroll())


@tool
def browser_screenshot(filename: str = "screenshot.png") -> str:
    """
    التقاط لقطة شاشة للصفحة الحالية.

    Args:
        filename: اسم ملف لقطة الشاشة

    Returns:
        مسار ملف لقطة الشاشة
    """
    async def _screenshot():
        browser, page = await _get_browser_and_page()
        path = f"/tmp/{filename}"
        await page.screenshot(path=path, full_page=True)
        return f"📸 تم حفظ لقطة الشاشة في: {path}"

    return _run_async(_screenshot())


@tool
def browser_console_exec(script: str) -> str:
    """
    تنفيذ كود JavaScript في المتصفح.

    Args:
        script: كود JavaScript المراد تنفيذه

    Returns:
        نتيجة التنفيذ
    """
    async def _console():
        browser, page = await _get_browser_and_page()
        try:
            result = await page.evaluate(script)
            return f"✅ نتيجة JavaScript: {result}"
        except Exception as e:
            return f"❌ خطأ في JavaScript: {e}"

    return _run_async(_console())


@tool
def browser_get_text() -> str:
    """
    استخراج النص المرئي من الصفحة الحالية.

    Returns:
        نص الصفحة
    """
    async def _get_text():
        browser, page = await _get_browser_and_page()
        text = await page.inner_text("body")
        # تقليل النص
        if len(text) > 5000:
            text = text[:5000] + "\n... [تم اقتطاع النص]"
        return f"📄 نص الصفحة:\n\n{text}"

    return _run_async(_get_text())


@tool
def browser_restart() -> str:
    """
    إعادة تشغيل المتصفح (إغلاق وفتح جديد).

    Returns:
        رسالة تأكيد
    """
    async def _restart():
        global _browser, _page
        if _browser:
            await _browser.close()
            _browser = None
            _page = None
        browser, page = await _get_browser_and_page()
        return "✅ تم إعادة تشغيل المتصفح"

    return _run_async(_restart())


# قائمة كل أدوات المتصفح
BROWSER_TOOLS = [
    browser_navigate, browser_view, browser_click, browser_input,
    browser_press_key, browser_scroll, browser_screenshot,
    browser_console_exec, browser_get_text, browser_restart
]
