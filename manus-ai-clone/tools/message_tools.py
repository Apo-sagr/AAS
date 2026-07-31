# ============================================================
# tools/message_tools.py — أدوات المراسلة
# تحاكي أدوات Manus: message_notify_user, message_ask_user
# ============================================================
"""أدوات المراسلة — تحاكي أدوات Manus AI للتواصل مع المستخدم"""

import asyncio
from typing import Optional
from langchain_core.tools import tool

# قائمة انتظار الرسائل (تُستخدم مع WebSocket)
_message_queue: list = []
_pending_questions: dict = {}


@tool
def message_notify_user(message: str) -> str:
    """
    إرسال إشعار غير معطل إلى المستخدم.
    لا يتطلب رداً من المستخدم. يستخدم لتأكيد الاستلام
    وتقديم تحديثات التقدم.

    Args:
        message: الرسالة المراد إرسالها للمستخدم

    Returns:
        رسالة تأكيد
    """
    _message_queue.append({
        "type": "notify",
        "message": message
    })
    return f"✅ تم إرسال الإشعار: {message}"


@tool
def message_ask_user(question: str, attachments: str = "") -> str:
    """
    طرح سؤال على المستخدم وانتظار الرد.
    هذا أداة معطلة — يجب الرد على السؤال قبل المتابعة.
    تستخدم لطلب التوضيحات أو التأكيدات أو جمع معلومات إضافية.

    Args:
        question: السؤال المراد طرحه على المستخدم
        attachments: مسارات الملفات المراد إرفاقها (مفصولة بفواصل)

    Returns:
        رد المستخدم
    """
    # في الواقع، هذا يرسل السؤال عبر WebSocket وينتظر الرد
    # هنا نضع placeholder — يتم استبداله بالتنفيذ الفعلي عبر WebSocket
    _message_queue.append({
        "type": "ask",
        "message": question,
        "attachments": attachments
    })

    # في الإنتاج، هنا يتم انتظار رد المستخدم
    # من خلال WebSocket connection
    return f"⏳ تم طرح السؤال على المستخدم: {question}"


def get_pending_messages() -> list:
    """الحصول على الرسائل المعلقة ومسحها"""
    global _message_queue
    messages = _message_queue.copy()
    _message_queue.clear()
    return messages


# قائمة كل أدوات المراسلة
MESSAGE_TOOLS = [message_notify_user, message_ask_user]
