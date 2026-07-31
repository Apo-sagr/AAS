# ============================================================
# tools/youtube_tools.py — أدوات استخراج وتلخيص نصوص YouTube
# ============================================================
"""
أدوات YouTube:
- استخراج النص الكامل لأي فيديو YouTube
- تلخيص الفيديو تلقائيًا
- استخراج النصوص بلغات متعددة

المصدر المفتوح: youtube-transcript-api
الرخصة: MIT
الرابط: https://github.com/jdepoix/youtube-transcript-api
"""

from langchain_core.tools import tool
from typing import Optional
import logging
import re
import os

logger = logging.getLogger(__name__)


def _extract_video_id(url_or_id: str) -> str:
    """استخراج معرّف الفيديو من رابط YouTube أو إرجاعه كما هو إذا كان معرّفًا."""
    if not url_or_id:
        return ""
    # إذا كان معرّفًا خالصًا (11 حرفًا)
    if re.match(r'^[a-zA-Z0-9_-]{11}$', url_or_id):
        return url_or_id
    # أنماط الروابط الشائعة
    patterns = [
        r'(?:youtube\.com/watch\?v=|youtu\.be/|youtube\.com/embed/|youtube\.com/shorts/)([a-zA-Z0-9_-]{11})',
        r'youtube\.com/watch\?.*v=([a-zA-Z0-9_-]{11})',
    ]
    for pattern in patterns:
        match = re.search(pattern, url_or_id)
        if match:
            return match.group(1)
    return url_or_id


@tool
def get_youtube_transcript(
    video_url: str,
    language: str = "ar",
    preserve_timestamps: bool = False,
) -> str:
    """
    استخراج النص الكامل لفيديو YouTube.

    Args:
        video_url: رابط فيديو YouTube أو معرّف الفيديو
        language: رمز اللغة المطلوب (ar, en, fr...). افتراضي ar
        preserve_timestamps: هل نُبقي الطوابع الزمنية؟ افتراضي False

    Returns:
        النص الكامل للفيديو أو رسالة خطأ
    """
    try:
        from youtube_transcript_api import YouTubeTranscriptApi, TranscriptsDisabled, NoTranscriptFound

        video_id = _extract_video_id(video_url)
        if not video_id:
            return "❌ تعذّر استخراج معرّف الفيديو من الرابط المُدخل."

        # محاولة الحصول على النص باللغة المطلوبة ثم بلغات بديلة
        languages_to_try = [
            [language] if language != "ar" else ["ar", "ar-SA"],
            ["en", "en-US"],
            ["a." + language],  # الترجمة التلقائية
        ]

        transcript_list = None
        for langs in languages_to_try:
            try:
                transcript_list = YouTubeTranscriptApi.get_transcript(video_id, languages=langs)
                break
            except (NoTranscriptFound, TranscriptsDisabled):
                continue

        # محاولة أخيرة: جلب أي لغة متاحة ثم ترجمة تلقائية
        if transcript_list is None:
            try:
                available = YouTubeTranscriptApi.list_transcripts(video_id)
                for t in available:
                    if t.is_translatable:
                        translated = t.translate(language)
                        transcript_list = translated.fetch()
                        break
                    else:
                        transcript_list = t.fetch()
                        break
            except Exception as inner_e:
                logger.warning(f"yt fallback failed: {inner_e}")

        if not transcript_list:
            return (
                f"❌ لا يوجد نص متاح للفيديو {video_id}.\n"
                "قد يكون الفيديو لا يحتوي على ترجمات أو النصوص مُعطّلة."
            )

        if preserve_timestamps:
            lines = []
            for snippet in transcript_list:
                start = snippet.get("start", 0)
                text = snippet.get("text", "").strip()
                mins = int(start // 60)
                secs = int(start % 60)
                lines.append(f"[{mins:02d}:{secs:02d}] {text}")
            full_text = "\n".join(lines)
        else:
            full_text = " ".join(
                snippet.get("text", "").strip() for snippet in transcript_list
            )
            # تنظيف الفراغات المكررة
            full_text = re.sub(r'\s+', ' ', full_text).strip()

        word_count = len(full_text.split())
        return (
            f"✅ تم استخراج نص الفيديو بنجاح!\n"
            f"📊 عدد الكلمات: {word_count}\n"
            f"🌐 اللغة: {language}\n"
            f"{'─' * 50}\n\n"
            f"{full_text}"
        )

    except ImportError:
        return (
            "❌ مكتبة youtube-transcript-api غير مثبّتة.\n"
            "ثبّتها عبر: pip install youtube-transcript-api"
        )
    except TranscriptsDisabled:
        return f"❌ النصوص مُعطّلة لهذا الفيديو: {video_id}"
    except Exception as e:
        logger.error(f"YouTube transcript error: {e}")
        return f"❌ خطأ أثناء استخراج النص: {str(e)}"


@tool
def summarize_youtube_video(
    video_url: str,
    language: str = "ar",
    max_length: int = 500,
) -> str:
    """
    استخراج النص من فيديو YouTube ثم تلخيصه باستخدام نموذج اللغة.

    Args:
        video_url: رابط فيديو YouTube أو معرّف الفيديو
        language: لغة النص المطلوب (افتراضي ar)
        max_length: الحد الأقصى لطول الملخص بالكلمات (افتراضي 500)

    Returns:
        ملخص الفيديو أو رسالة خطأ
    """
    try:
        from youtube_transcript_api import YouTubeTranscriptApi

        video_id = _extract_video_id(video_url)
        if not video_id:
            return "❌ تعذّر استخراج معرّف الفيديو."

        # استخراج النص
        try:
            transcript = YouTubeTranscriptApi.get_transcript(
                video_id,
                languages=[language, "en"] if language != "ar" else ["ar", "en"],
            )
        except Exception:
            available = YouTubeTranscriptApi.list_transcripts(video_id)
            transcript = None
            for t in available:
                if t.is_translatable:
                    transcript = t.translate(language).fetch()
                    break
                transcript = t.fetch()
                break
            if transcript is None:
                return "❌ لا يوجد نص متاح لهذا الفيديو."

        full_text = " ".join(s.get("text", "").strip() for s in transcript)
        full_text = re.sub(r'\s+', ' ', full_text).strip()

        # تلخيص باستخدام LM Studio أو OpenAI-compatible
        import httpx

        lm_studio_url = os.getenv("LM_STUDIO_URL", "http://localhost:1234/v1")
        summary_prompt = (
            f"يليك نص فيديو من YouTube. لخّص المحتوى بشكل مُركّز ومفيد "
            f"بحد أقصى {max_length} كلمة. اكتب الملخص باللغة {language}:\n\n"
            f"{full_text[:8000]}"
        )

        try:
            response = httpx.post(
                f"{lm_studio_url}/chat/completions",
                json={
                    "model": os.getenv("LM_STUDIO_MODEL", "local-model"),
                    "messages": [{"role": "user", "content": summary_prompt}],
                    "temperature": 0.3,
                    "max_tokens": 1500,
                },
                timeout=120,
            )
            response.raise_for_status()
            summary = response.json()["choices"][0]["message"]["content"]
            return (
                f"✅ ملخص فيديو YouTube\n"
                f"📊 النص الأصلي: {len(full_text.split())} كلمة\n"
                f"{'─' * 50}\n\n{summary}"
            )
        except Exception as llm_err:
            logger.warning(f"LLM summary failed, returning raw text: {llm_err}")
            # إرجاع أول جزء من النص كبديل
            return (
                f"⚠️ تعذّر التلخيص عبر LLM، إليك النص الأصلي (مقتطَف):\n"
                f"{'─' * 50}\n\n{full_text[:3000]}"
            )

    except ImportError:
        return "❌ مكتبة youtube-transcript-api غير مثبّتة. ثبّتها: pip install youtube-transcript-api"
    except Exception as e:
        logger.error(f"YouTube summarize error: {e}")
        return f"❌ خطأ: {str(e)}"


@tool
def list_youtube_transcript_languages(video_url: str) -> str:
    """
    سرد اللغات المتاحة للنص في فيديو YouTube.

    Args:
        video_url: رابط فيديو YouTube أو معرّف الفيديو

    Returns:
        قائمة باللغات المتاحة أو رسالة خطأ
    """
    try:
        from youtube_transcript_api import YouTubeTranscriptApi

        video_id = _extract_video_id(video_url)
        transcript_list = YouTubeTranscriptApi.list_transcripts(video_id)

        lines = ["🌍 اللغات المتاحة لنص الفيديو:\n"]
        for transcript in transcript_list:
            status = "مُترجَمة تلقائيًا" if transcript.is_generated else "يدوية"
            translatable = " | قابلة للترجمة" if transcript.is_translatable else ""
            lines.append(
                f"  • {transcript.language} ({transcript.language_code}) "
                f"— {status}{translatable}"
            )
        return "\n".join(lines)

    except ImportError:
        return "❌ ثبّت: pip install youtube-transcript-api"
    except Exception as e:
        return f"❌ خطأ: {str(e)}"


# تصدير قائمة الأدوات
YOUTUBE_TOOLS = [
    get_youtube_transcript,
    summarize_youtube_video,
    list_youtube_transcript_languages,
]
