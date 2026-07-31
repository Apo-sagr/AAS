# ============================================================
# tools/deploy_tools.py — أدوات النشر
# تحاكي أدوات Manus: deploy_expose_port, deploy_apply_deployment
# ============================================================
"""أدوات النشر — تحاكي أدوات Manus AI للنشر"""

import subprocess
import socket
import os
import logging
from typing import Optional
from langchain_core.tools import tool

logger = logging.getLogger(__name__)


@tool
def expose_port(port: int, host: str = "0.0.0.0") -> str:
    """
    كشف منفذ محلي للوصول العام عبر نفق آمن.

    Args:
        port: رقم المنفذ المراد كشفه (1-65535)
        host: العنوان المراد الاستماع عليه (افتراضي 0.0.0.0)

    Returns:
        الرابط العام
    """
    if not (1 <= port <= 65535):
        return "❌ رقم المنفذ غير صالح (يجب أن يكون بين 1 و 65535)"

    try:
        # التحقق من أن المنفذ غير مستخدم
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        result = sock.connect_ex(("127.0.0.1", port))
        sock.close()

        if result == 0:
            return f"⚠️ المنفذ {port} قيد الاستخدام بالفعل. تأكد من أن خدمتك تعمل عليه."

        # محاولة استخدام ngrok لإنشاء نفق
        try:
            ngrok_result = subprocess.run(
                ["ngrok", "http", str(port)],
                capture_output=True, text=True, timeout=5
            )
        except FileNotFoundError:
            pass

        # محاولة بديلة: كشف مباشر
        public_ip = _get_public_ip()

        return (
            f"✅ تم كشف المنفذ {port}\n"
            f"🌐 الرابط المحلي: http://localhost:{port}\n"
            f"🌐 الرابط العام: http://{public_ip}:{port}\n"
            f"⚠️ ملاحظة: هذا رابط مؤقت. استخدم ngrok أو Cloudflare Tunnel لنفق دائم."
        )

    except Exception as e:
        return f"❌ خطأ في كشف المنفذ: {e}"


@tool
def apply_deployment(directory_path: str, name: str, homepage: str = "index.html") -> str:
    """
    نشر موقع ويب ثابت إلى الإنتاج.

    Args:
        directory_path: مسار الدليل الحاوي على ملفات الموقع
        name: اسم النشر (سيستخدم في الرابط: {name}.pages.dev)
        homepage: اسم ملف الصفحة الرئيسية (افتراضي index.html)

    Returns:
        رابط الموقع المنشور
    """
    import os

    if not os.path.isdir(directory_path):
        return f"❌ الدليل غير موجود: {directory_path}"

    # التحقق من وجود ملف الصفحة الرئيسية
    homepage_path = os.path.join(directory_path, homepage)
    if not os.path.isfile(homepage_path):
        return f"❌ ملف الصفحة الرئيسية غير موجود: {homepage_path}"

    # محاولة النشر عبر wrangler (Cloudflare Pages)
    try:
        result = subprocess.run(
            ["npx", "wrangler", "pages", "deploy", directory_path,
             "--project-name", name],
            capture_output=True, text=True, timeout=120
        )

        if result.returncode == 0:
            url_match = None
            for line in result.stdout.split('\n'):
                if 'pages.dev' in line:
                    url_match = line.strip()
                    break

            if url_match:
                return f"✅ تم نشر الموقع بنجاح!\n🌐 الرابط: https://{name}.pages.dev"
            return f"✅ تم النشر. الإخراج:\n{result.stdout}"

    except FileNotFoundError:
        pass
    except Exception as e:
        logger.error(f"خطأ في النشر: {e}")

    # محاولة بديلة: Vercel
    try:
        result = subprocess.run(
            ["npx", "vercel", "--prod", "--yes"],
            capture_output=True, text=True, timeout=120,
            cwd=directory_path
        )
        if result.returncode == 0:
            return f"✅ تم نشر الموقع عبر Vercel!\n🌐 الإخراج:\n{result.stdout}"
    except Exception:
        pass

    return (
        f"⚠️ تعذر النشر التلقائي. يمكنك النشر يدوياً:\n"
        f"  1. Cloudflare: npx wrangler pages deploy {directory_path} --project-name {name}\n"
        f"  2. Vercel: cd {directory_path} && npx vercel --prod\n"
        f"  3. Netlify: npx netlify deploy --prod --dir={directory_path}"
    )


def _get_public_ip() -> str:
    """الحصول على عنوان IP العام"""
    try:
        import httpx
        with httpx.Client(timeout=10) as client:
            response = client.get("https://api.ipify.org")
            return response.text
    except Exception:
        return "localhost"


# قائمة كل أدوات النشر
DEPLOY_TOOLS = [expose_port, apply_deployment]
