# ============================================================
# tools/productivity_tools.py — أدوات الإنتاجية والتواصل
# ============================================================
"""
أدوات الإنتاجية:
- إرسال واستقبال البريد الإلكتروني
- إرسال رسائل Telegram
- إرسال رسائل Slack
- إدارة مهام عبر GitHub Issues
"""

from langchain_core.tools import tool
from typing import Optional
import logging
import os
import smtplib
import imaplib
import email
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

logger = logging.getLogger(__name__)


# ---------------------------------------------------------- #
# البريد الإلكتروني
# ---------------------------------------------------------- #

@tool
def send_email(
    to: str,
    subject: str,
    body: str,
    html: bool = False,
    cc: str = "",
    attachment_path: str = "",
) -> str:
    """
    إرسال بريد إلكتروني عبر SMTP.

    Args:
        to: عنوان البريد الإلكتروني للمستلم
        subject: عنوان الرسالة
        body: محتوى الرسالة
        html: هل المحتوى بصيغة HTML؟ (افتراضي False)
        cc: عناوين CC اختيارية (مفصولة بفواصل)
        attachment_path: مسار ملف مرفق (اختياري)

    Returns:
        تأكيد الإرسال أو رسالة خطأ
    """
    try:
        smtp_host = os.getenv("SMTP_HOST", "smtp.gmail.com")
        smtp_port = int(os.getenv("SMTP_PORT", "587"))
        smtp_user = os.getenv("SMTP_USER", "")
        smtp_pass = os.getenv("SMTP_PASS", "")

        if not smtp_user or not smtp_pass:
            return (
                "❌ مطلوب تعيين SMTP_USER و SMTP_PASS في ملف .env\n"
                "مثال: Gmail → SMTP_HOST=smtp.gmail.com, SMTP_PORT=587"
            )

        msg = MIMEMultipart("alternative" if html else "mixed")
        msg["From"] = smtp_user
        msg["To"] = to
        msg["Subject"] = subject
        if cc:
            msg["Cc"] = cc

        content_type = "text/html" if html else "text/plain"
        msg.attach(MIMEText(body, content_type, "utf-8"))

        # إرفاق ملف إن وُجد
        if attachment_path and os.path.exists(attachment_path):
            from email.mime.base import MIMEBase
            from email import encoders
            import os as os_mod

            with open(attachment_path, "rb") as f:
                part = MIMEBase("application", "octet-stream")
                part.set_payload(f.read())
            encoders.encode_base64(part)
            part.add_header(
                "Content-Disposition",
                f"attachment; filename={os_mod.path.basename(attachment_path)}",
            )
            msg.attach(part)

        with smtplib.SMTP(smtp_host, smtp_port) as server:
            server.ehlo()
            server.starttls()
            server.login(smtp_user, smtp_pass)
            recipients = [to] + [c.strip() for c in cc.split(",") if c.strip()]
            server.sendmail(smtp_user, recipients, msg.as_string())

        return f"✅ تم إرسال البريد الإلكتروني بنجاح إلى: {to}"

    except smtplib.SMTPAuthenticationError:
        return (
            "❌ فشل المصادقة مع خادم SMTP. تأكد من:\n"
            "  1. صحة البريد وكلمة المرور\n"
            "  2. تفعيل 'تطبيقات أقل أماناً' في إعدادات Gmail\n"
            "  3. استخدام App Password إذا كان 2FA مفعّل"
        )
    except Exception as e:
        return f"❌ خطأ في إرسال البريد: {e}"


@tool
def read_emails(max_emails: int = 5, search_query: str = "ALL", folder: str = "INBOX") -> str:
    """
    قراءة آخر رسائل البريد الإلكتروني عبر IMAP.

    Args:
        max_emails: عدد الرسائل المراد قراءتها (افتراضي 5)
        search_query: معايير البحث: "ALL", "UNSEEN", "FROM user@example.com"
        folder: المجلد: "INBOX", "Sent", "Drafts"

    Returns:
        قائمة بالرسائل مع المرسل والعنوان والتاريخ
    """
    try:
        imap_host = os.getenv("IMAP_HOST", "imap.gmail.com")
        imap_port = int(os.getenv("IMAP_PORT", "993"))
        imap_user = os.getenv("IMAP_USER", os.getenv("SMTP_USER", ""))
        imap_pass = os.getenv("IMAP_PASS", os.getenv("SMTP_PASS", ""))

        if not imap_user or not imap_pass:
            return "❌ مطلوب تعيين IMAP_HOST و IMAP_USER و IMAP_PASS في ملف .env"

        mail = imaplib.IMAP4_SSL(imap_host, imap_port)
        mail.login(imap_user, imap_pass)
        mail.select(folder)

        status, messages = mail.search(None, search_query)
        email_ids = messages[0].split()[-max_emails:]

        if not email_ids:
            mail.logout()
            return f"📭 لا توجد رسائل في '{folder}' بمعايير '{search_query}'"

        output_lines = [f"📬 آخر {len(email_ids)} رسالة في '{folder}':\n"]
        for eid in reversed(email_ids):
            status, data = mail.fetch(eid, "(RFC822)")
            raw_email = data[0][1]
            msg = email.message_from_bytes(raw_email)

            subject = msg.get("Subject", "بدون عنوان")
            from_addr = msg.get("From", "مجهول")
            date = msg.get("Date", "")
            body_text = ""

            if msg.is_multipart():
                for part in msg.walk():
                    if part.get_content_type() == "text/plain":
                        body_text = part.get_payload(decode=True).decode("utf-8", errors="ignore")[:300]
                        break
            else:
                body_text = msg.get_payload(decode=True).decode("utf-8", errors="ignore")[:300]

            output_lines.append(f"📧 من: {from_addr}")
            output_lines.append(f"   الموضوع: {subject}")
            output_lines.append(f"   التاريخ: {date}")
            output_lines.append(f"   المحتوى: {body_text[:200]}\n")

        mail.logout()
        return '\n'.join(output_lines)

    except Exception as e:
        return f"❌ خطأ في قراءة البريد: {e}"


# ---------------------------------------------------------- #
# Telegram Bot
# ---------------------------------------------------------- #

@tool
def send_telegram_message(chat_id: str, message: str, parse_mode: str = "Markdown") -> str:
    """
    إرسال رسالة عبر Telegram Bot API.

    Args:
        chat_id: معرّف المحادثة (رقم أو اسم قناة مثل @channel_name)
        message: نص الرسالة
        parse_mode: صيغة التنسيق: "Markdown", "HTML", "None"

    Returns:
        تأكيد الإرسال أو رسالة خطأ
    """
    try:
        import httpx

        bot_token = os.getenv("TELEGRAM_BOT_TOKEN", "")
        if not bot_token:
            return (
                "❌ مطلوب تعيين TELEGRAM_BOT_TOKEN في ملف .env\n"
                "احصل عليه من @BotFather على Telegram"
            )

        url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
        data = {
            "chat_id": chat_id,
            "text": message,
            "parse_mode": parse_mode,
        }

        with httpx.Client(timeout=30) as client:
            response = client.post(url, json=data)
            response.raise_for_status()

        result = response.json()
        if result.get("ok"):
            return f"✅ تم إرسال رسالة Telegram إلى {chat_id}"
        else:
            return f"❌ فشل إرسال Telegram: {result.get('description', 'خطأ مجهول')}"

    except Exception as e:
        return f"❌ خطأ في Telegram: {e}"


@tool
def send_telegram_photo(chat_id: str, photo_path: str, caption: str = "") -> str:
    """
    إرسال صورة عبر Telegram Bot API.

    Args:
        chat_id: معرّف المحادثة
        photo_path: مسار ملف الصورة
        caption: وصف الصورة (اختياري)

    Returns:
        تأكيد الإرسال أو رسالة خطأ
    """
    try:
        import httpx

        bot_token = os.getenv("TELEGRAM_BOT_TOKEN", "")
        if not bot_token:
            return "❌ مطلوب تعيين TELEGRAM_BOT_TOKEN في ملف .env"

        if not os.path.exists(photo_path):
            return f"❌ ملف الصورة غير موجود: {photo_path}"

        url = f"https://api.telegram.org/bot{bot_token}/sendPhoto"
        with open(photo_path, "rb") as photo:
            files = {"photo": photo}
            data = {"chat_id": chat_id}
            if caption:
                data["caption"] = caption

            with httpx.Client(timeout=60) as client:
                response = client.post(url, data=data, files=files)
                response.raise_for_status()

        result = response.json()
        if result.get("ok"):
            return f"✅ تم إرسال صورة Telegram إلى {chat_id}"
        else:
            return f"❌ فشل إرسال الصورة: {result.get('description', 'خطأ مجهول')}"

    except Exception as e:
        return f"❌ خطأ في إرسال صورة Telegram: {e}"


# ---------------------------------------------------------- #
# Slack
# ---------------------------------------------------------- #

@tool
def send_slack_message(channel: str, message: str) -> str:
    """
    إرسال رسالة إلى قناة Slack عبر Webhook.

    Args:
        channel: اسم القناة (مثل #general)
        message: نص الرسالة

    Returns:
        تأكيد الإرسال أو رسالة خطأ
    """
    try:
        import httpx

        webhook_url = os.getenv("SLACK_WEBHOOK_URL", "")
        if not webhook_url:
            return (
                "❌ مطلوب تعيين SLACK_WEBHOOK_URL في ملف .env\n"
                "أضف Incoming Webhook من: Settings → Manage apps → Incoming Webhooks"
            )

        data = {
            "channel": channel,
            "text": message,
        }

        with httpx.Client(timeout=30) as client:
            response = client.post(webhook_url, json=data)
            response.raise_for_status()

        return f"✅ تم إرسال رسالة Slack إلى {channel}"

    except Exception as e:
        return f"❌ خطأ في Slack: {e}"


# ---------------------------------------------------------- #
# GitHub Management
# ---------------------------------------------------------- #

@tool
def github_create_issue(
    repo: str,
    title: str,
    body: str,
    labels: str = "",
) -> str:
    """
    إنشاء Issue جديد في مستودع GitHub.

    Args:
        repo: اسم المستودع بصيغة "owner/repo"
        title: عنوان الـ Issue
        body: وصف الـ Issue
        labels: تسميات مفصولة بفواصل (اختياري)

    Returns:
        رابط الـ Issue المُنشأ أو رسالة خطأ
    """
    try:
        from github import Github
        import os

        token = os.getenv("GITHUB_TOKEN", "")
        if not token:
            return "❌ مطلوب تعيين GITHUB_TOKEN في ملف .env"

        g = Github(token)
        repository = g.get_repo(repo)

        label_list = [l.strip() for l in labels.split(",") if l.strip()] if labels else []
        issue = repository.create_issue(
            title=title,
            body=body,
            labels=label_list,
        )

        return (
            f"✅ تم إنشاء Issue جديد:\n"
            f"   📌 العنوان: {issue.title}\n"
            f"   🔗 الرابط: {issue.html_url}\n"
            f"   🏷️ التسميات: {', '.join(label_list) if label_list else 'بدون تسميات'}"
        )

    except Exception as e:
        return f"❌ خطأ في GitHub: {e}"


@tool
def github_clone_repo(repo: str, target_dir: str = "") -> str:
    """
    استنساخ مستودع GitHub.

    Args:
        repo: اسم المستودع بصيغة "owner/repo" أو رابط كامل
        target_dir: مجلد الهدف (اختياري)

    Returns:
        تأكيد الاستنساخ مع مسار المجلد
    """
    try:
        import subprocess
        import os

        if not repo.startswith("http"):
            token = os.getenv("GITHUB_TOKEN", "")
            if token:
                repo_url = f"https://{token}@github.com/{repo}.git"
            else:
                repo_url = f"https://github.com/{repo}.git"
        else:
            repo_url = repo

        dir_name = repo.split("/")[-1].replace(".git", "")
        if target_dir:
            clone_path = os.path.join(target_dir, dir_name)
        else:
            clone_path = os.path.join(os.getcwd(), dir_name)

        subprocess.run(
            ["git", "clone", repo_url, clone_path],
            check=True,
            capture_output=True,
            timeout=300,
        )

        return f"✅ تم استنساخ المستودع إلى: {clone_path}"

    except subprocess.TimeoutExpired:
        return "❌ انتهت مهلة استنساخ المستودع (5 دقائق)"
    except subprocess.CalledProcessError as e:
        return f"❌ فشل استنساخ المستودع: {e.stderr.decode()[:500]}"
    except Exception as e:
        return f"❌ خطأ في الاستنساخ: {e}"


# قائمة كل أدوات الإنتاجية
PRODUCTIVITY_TOOLS = [
    send_email,
    read_emails,
    send_telegram_message,
    send_telegram_photo,
    send_slack_message,
    github_create_issue,
    github_clone_repo,
]
