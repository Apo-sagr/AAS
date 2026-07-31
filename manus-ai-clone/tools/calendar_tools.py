# ============================================================
# tools/calendar_tools.py — أدوات تكامل Google Calendar
# ============================================================
"""
أدوات Google Calendar:
- سرد الأحداث القادمة
- إنشاء حدث جديد
- البحث عن الأحداث
- حذف حدث

المصدر المفتوح: google-api-python-client + google-auth
الرخصة: Apache 2.0
الرابط: https://github.com/googleapis/google-api-python-client

المتطلبات:
- GOOGLE_CREDENTIALS_FILE: ملف JSON بيانات اعتماد الخدمة
  (من Google Cloud Console → Service Account → JSON)
- مشاركة التقويم مع بريد حساب الخدمة
"""

from langchain_core.tools import tool
from typing import Optional
import logging
import os
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


def _get_calendar_service():
    """إنشاء خدمة Google Calendar مع التحقق من البيانات."""
    creds_file = os.getenv("GOOGLE_CREDENTIALS_FILE", "./data/google-credentials.json")
    if not os.path.exists(creds_file):
        raise ValueError(
            f"❌ ملف بيانات اعتماد Google غير موجود: {creds_file}\n"
            "نزّله من Google Cloud Console:\n"
            "1. أنشئ مشروعًا في https://console.cloud.google.com\n"
            "2. فعّل Google Calendar API\n"
            "3. أنشئ Service Account ونزّل ملف JSON\n"
            "4. ضعه في المسار المحدد وشارك التقويم مع بريد الحساب"
        )

    from google.oauth2 import service_account
    from googleapiclient.discovery import build

    scopes = ["https://www.googleapis.com/auth/calendar"]
    creds = service_account.Credentials.from_service_account_file(creds_file, scopes=scopes)
    return build("calendar", "v3", credentials=creds)


@tool
def list_calendar_events(
    max_results: int = 10,
    days_ahead: int = 30,
    calendar_id: str = "primary",
) -> str:
    """
    سرد الأحداث القادمة في Google Calendar.

    Args:
        max_results: الحد الأقصى لعدد الأحداث (افتراضي 10)
        days_ahead: عدد الأيام القادمة للبحث (افتراضي 30)
        calendar_id: معرّف التقويم (افتراضي primary)

    Returns:
        قائمة الأحداث مع التواريخ والأوقات
    """
    try:
        service = _get_calendar_service()
        now = datetime.utcnow().isoformat() + "Z"
        future = (datetime.utcnow() + timedelta(days=days_ahead)).isoformat() + "Z"

        events_result = service.events().list(
            calendarId=calendar_id,
            timeMin=now,
            timeMax=future,
            maxResults=min(max_results, 250),
            singleEvents=True,
            orderBy="startTime",
        ).execute()

        events = events_result.get("items", [])

        if not events:
            return f"📅 لا توجد أحداث قادمة خلال {days_ahead} يومًا القادمة."

        lines = [f"✅ الأحداث القادمة ({len(events)} حدث):\n"]
        for event in events:
            summary = event.get("summary", "(بدون عنوان)")
            start = event.get("start", {}).get("dateTime", event.get("start", {}).get("date", ""))
            end = event.get("end", {}).get("dateTime", event.get("end", {}).get("date", ""))
            location = event.get("location", "")
            eid = event.get("id", "")

            lines.append(f"  📌 {summary}")
            lines.append(f"     🕐 البداية: {start}")
            lines.append(f"     🕐 النهاية: {end}")
            if location:
                lines.append(f"     📍 الموقع: {location}")
            lines.append(f"     🆔 {eid}")
            lines.append("")

        return "\n".join(lines)

    except ValueError as e:
        return str(e)
    except ImportError:
        return "❌ ثبّت: pip install google-api-python-client google-auth-oauthlib"
    except Exception as e:
        logger.error(f"Calendar list error: {e}")
        return f"❌ خطأ: {str(e)}"


@tool
def create_calendar_event(
    summary: str,
    start_time: str,
    end_time: str,
    description: str = "",
    location: str = "",
    attendees: str = "",
    calendar_id: str = "primary",
) -> str:
    """
    إنشاء حدث جديد في Google Calendar.

    Args:
        summary: عنوان الحدث
        start_time: وقت البداية (ISO 8601: 2024-12-25T14:00:00)
        end_time: وقت النهاية (ISO 8601: 2024-12-25T15:00:00)
        description: وصف الحدث (اختياري)
        location: الموقع (اختياري)
        attendees: قائمة الم Emails مفصولة بفواصل (اختياري)
        calendar_id: معرّف التقويم (افتراضي primary)

    Returns:
        تأكيد الإنشاء مع رابط الحدث
    """
    try:
        service = _get_calendar_service()

        event_body = {
            "summary": summary,
            "start": {
                "dateTime": start_time,
                "timeZone": os.getenv("CALENDAR_TIMEZONE", "Asia/Riyadh"),
            },
            "end": {
                "dateTime": end_time,
                "timeZone": os.getenv("CALENDAR_TIMEZONE", "Asia/Riyadh"),
            },
        }

        if description:
            event_body["description"] = description
        if location:
            event_body["location"] = location
        if attendees:
            email_list = [e.strip() for e in attendees.split(",") if e.strip()]
            event_body["attendees"] = [{"email": e} for e in email_list]

        event = service.events().insert(calendarId=calendar_id, body=event_body).execute()

        return (
            f"✅ تم إنشاء الحدث بنجاح!\n"
            f"📌 العنوان: {summary}\n"
            f"🕐 البداية: {start_time}\n"
            f"🕐 النهاية: {end_time}\n"
            f"🔗 الرابط: {event.get('htmlLink', '')}\n"
            f"🆔 ID: {event.get('id', '')}"
        )

    except ValueError as e:
        return str(e)
    except ImportError:
        return "❌ ثبّت: pip install google-api-python-client google-auth-oauthlib"
    except Exception as e:
        logger.error(f"Calendar create error: {e}")
        return f"❌ خطأ في إنشاء الحدث: {str(e)}"


@tool
def search_calendar_events(
    query: str,
    max_results: int = 10,
    calendar_id: str = "primary",
) -> str:
    """
    البحث عن أحداث في Google Calendar بالنص.

    Args:
        query: نص البحث
        max_results: الحد الأقصى للنتائج
        calendar_id: معرّف التقويم

    Returns:
        الأحداث المطابقة
    """
    try:
        service = _get_calendar_service()

        # البحث في الأحداث القادمة والسابقة
        past = (datetime.utcnow() - timedelta(days=365)).isoformat() + "Z"
        future = (datetime.utcnow() + timedelta(days=365)).isoformat() + "Z"

        events_result = service.events().list(
            calendarId=calendar_id,
            timeMin=past,
            timeMax=future,
            maxResults=min(max_results, 250),
            singleEvents=True,
            orderBy="startTime",
            q=query,
        ).execute()

        events = events_result.get("items", [])
        if not events:
            return f"🔍 لا توجد أحداث مطابقة لـ: '{query}'"

        lines = [f"✅ نتائج البحث عن '{query}' ({len(events)}):\n"]
        for event in events:
            summary = event.get("summary", "(بدون عنوان)")
            start = event.get("start", {}).get("dateTime", event.get("start", {}).get("date", ""))
            lines.append(f"  📌 {summary} | 🕐 {start} | 🆔 {event.get('id', '')}")

        return "\n".join(lines)

    except ValueError as e:
        return str(e)
    except ImportError:
        return "❌ ثبّت: pip install google-api-python-client google-auth-oauthlib"
    except Exception as e:
        logger.error(f"Calendar search error: {e}")
        return f"❌ خطأ: {str(e)}"


@tool
def delete_calendar_event(
    event_id: str,
    calendar_id: str = "primary",
) -> str:
    """
    حذف حدث من Google Calendar.

    Args:
        event_id: معرّف الحدث (من list_calendar_events)
        calendar_id: معرّف التقويم

    Returns:
        تأكيد الحذف
    """
    try:
        service = _get_calendar_service()
        service.events().delete(calendarId=calendar_id, eventId=event_id).execute()
        return f"✅ تم حذف الحدث {event_id} بنجاح."

    except ValueError as e:
        return str(e)
    except ImportError:
        return "❌ ثبّت: pip install google-api-python-client google-auth-oauthlib"
    except Exception as e:
        logger.error(f"Calendar delete error: {e}")
        return f"❌ خطأ في الحذف: {str(e)}"


@tool
def list_calendar_list() -> str:
    """
    سرد جميع التقاويم المتاحة للحساب.

    Returns:
        قائمة التقاويم مع معرّفاتها
    """
    try:
        service = _get_calendar_service()
        calendars = service.calendarList().list().execute().get("items", [])

        if not calendars:
            return "📅 لا توجد تقاويم متاحة."

        lines = [f"✅ التقاويم المتاحة ({len(calendars)}):\n"]
        for cal in calendars:
            summary = cal.get("summary", "(بدون اسم)")
            cal_id = cal.get("id", "")
            primary = " (رئيسي)" if cal.get("primary") else ""
            lines.append(f"  📅 {summary}{primary}")
            lines.append(f"     ID: {cal_id}\n")

        return "\n".join(lines)

    except ValueError as e:
        return str(e)
    except ImportError:
        return "❌ ثبّت: pip install google-api-python-client google-auth-oauthlib"
    except Exception as e:
        logger.error(f"Calendar list error: {e}")
        return f"❌ خطأ: {str(e)}"


# تصدير قائمة الأدوات
CALENDAR_TOOLS = [
    list_calendar_events,
    create_calendar_event,
    search_calendar_events,
    delete_calendar_event,
    list_calendar_list,
]
