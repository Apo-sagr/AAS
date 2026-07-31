# ============================================================
# tools/vision_tools.py — أدوات تحليل الصور بنماذج الرؤية
# ============================================================
"""
أدوات تحليل الصور:
- تحليل محتوى الصور بنماذج الرؤية (Qwen2.5-VL / LLaVA عبر LM Studio)
- وصف الصور تلقائيًا
- استخراج المعلومات من الصور (نصوص، كائنات، مشاهد)
- الإجابة على أسئلة حول محتوى الصورة (VQA)

النماذج الموصى بها (من الوثيقة):
- Qwen2.5-VL (الأفضل للعربية + متعدد اللغات)
- LLaVA (سريع وخفيف)
- MiniCPM-V (مدمج)

كلها تعمل عبر LM Studio بواجهة OpenAI-compatible.
"""

from langchain_core.tools import tool
from typing import Optional
import logging
import os
import base64

logger = logging.getLogger(__name__)


def _encode_image_to_base64(image_path: str) -> str:
    """ترميز الصورة إلى base64 مع كشف نوع الملف."""
    ext = os.path.splitext(image_path)[1].lower()
    mime_map = {
        ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
        ".png": "image/png", ".gif": "image/gif",
        ".webp": "image/webp", ".bmp": "image/bmp",
    }
    mime = mime_map.get(ext, "image/jpeg")
    with open(image_path, "rb") as f:
        encoded = base64.b64encode(f.read()).decode("utf-8")
    return f"data:{mime};base64,{encoded}"


def _call_vision_model(
    image_base64: str,
    prompt: str,
    temperature: float = 0.3,
    max_tokens: int = 1000,
) -> str:
    """استدعاء نموذج الرؤية عبر LM Studio (OpenAI-compatible)."""
    import httpx

    lm_studio_url = os.getenv("LM_STUDIO_URL", "http://localhost:1234/v1")
    model_name = os.getenv("VISION_MODEL", os.getenv("LM_STUDIO_MODEL", "qwen2.5-vl"))

    response = httpx.post(
        f"{lm_studio_url}/chat/completions",
        json={
            "model": model_name,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {"url": image_base64},
                        },
                    ],
                }
            ],
            "temperature": temperature,
            "max_tokens": max_tokens,
        },
        timeout=120,
    )
    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"]


@tool
def analyze_image(
    image_path: str,
    question: str = "",
    detail_level: str = "medium",
) -> str:
    """
    تحليل محتوى صورة باستخدام نموذج الرؤية.

    Args:
        image_path: مسار الصورة على القرص
        question: سؤال اختياري حول الصورة (مثل "ما الأشياء الموجودة؟")
        detail_level: مستوى التفصيل (low/medium/high)

    Returns:
        وصف/تحليل الصورة أو إجابة على السؤال
    """
    try:
        if not os.path.exists(image_path):
            return f"❌ الصورة غير موجودة: {image_path}"

        image_base64 = _encode_image_to_base64(image_path)

        if question:
            prompt = f"أجب على السؤال التالي حول هذه الصورة بالتفصيل ({detail_level}):\n{question}"
        else:
            level_prompts = {
                "low": "صف هذه الصورة بإيجاز.",
                "medium": "صف هذه الصورة بالتفصيل: ذكر الكائنات والأشخاص والمشهد والألوان والنصوص إن وُجدت.",
                "high": "حلّل هذه الصورة بشكل شامل: صف كل التفاصيل، الكائنات، الأشخاص، التعابير، النصوص، السياق، والمشهد العام.",
            }
            prompt = level_prompts.get(detail_level, level_prompts["medium"])

        result = _call_vision_model(image_base64, prompt, max_tokens=1500)
        return f"✅ تحليل الصورة:\n{'─' * 40}\n{result}"

    except ImportError:
        return "❌ مطلوب httpx. ثبّته: pip install httpx"
    except Exception as e:
        logger.error(f"Vision analyze error: {e}")
        return (
            f"❌ خطأ في تحليل الصورة: {str(e)}\n"
            "تأكّد من تشغيل LM Studio وتحميل نموذج رؤية مثل Qwen2.5-VL."
        )


@tool
def extract_text_from_image_vision(
    image_path: str,
    language: str = "ar",
) -> str:
    """
    استخراج النص من صورة باستخدام نموذج الرؤية (بديل أعلى دقة من OCR التقليدي).

    Args:
        image_path: مسار الصورة
        language: لغة النص المتوقّع (افتراضي ar)

    Returns:
        النص المستخرج من الصورة
    """
    try:
        if not os.path.exists(image_path):
            return f"❌ الصورة غير موجودة: {image_path}"

        image_base64 = _encode_image_to_base64(image_path)
        prompt = (
            f"استخرج كل النص الظاهر في هذه الصورة بدقة عالية. "
            f"النص متوقّع باللغة: {language}. "
            "أعد النص فقط دون أي تعليق إضافي."
        )

        result = _call_vision_model(image_base64, prompt, temperature=0.1, max_tokens=2000)
        return f"✅ النص المستخرج (عبر نموذج الرؤية):\n{'─' * 40}\n{result}"

    except Exception as e:
        logger.error(f"Vision OCR error: {e}")
        return f"❌ خطأ: {str(e)}"


@tool
def describe_image_scene(image_path: str) -> str:
    """
    وصف المشهد العام للصورة (مفيد للفهرسة والبحث).

    Args:
        image_path: مسار الصورة

    Returns:
        وصف مُركّز للمشهد
    """
    try:
        if not os.path.exists(image_path):
            return f"❌ الصورة غير موجودة: {image_path}"

        image_base64 = _encode_image_to_base64(image_path)
        prompt = (
            "صف مشهد هذه الصورة في جملة واحدة مُركّزة، مع ذكر: "
            "نوع المشهد، الأشياء الرئيسية، الإضاءة، والمزاج العام."
        )

        result = _call_vision_model(image_base64, prompt, max_tokens=300)
        return f"✅ وصف المشهد: {result}"

    except Exception as e:
        logger.error(f"Scene description error: {e}")
        return f"❌ خطأ: {str(e)}"


@tool
def compare_images(image_path_1: str, image_path_2: str) -> str:
    """
    مقارنة صورتين والعثور على أوجه التشابه والاختلاف.

    Args:
        image_path_1: مسار الصورة الأولى
        image_path_2: مسار الصورة الثانية

    Returns:
        تحليل المقارنة بين الصورتين
    """
    try:
        for p in [image_path_1, image_path_2]:
            if not os.path.exists(p):
                return f"❌ الصورة غير موجودة: {p}"

        img1 = _encode_image_to_base64(image_path_1)
        img2 = _encode_image_to_base64(image_path_2)

        import httpx
        lm_studio_url = os.getenv("LM_STUDIO_URL", "http://localhost:1234/v1")
        model_name = os.getenv("VISION_MODEL", os.getenv("LM_STUDIO_MODEL", "qwen2.5-vl"))

        response = httpx.post(
            f"{lm_studio_url}/chat/completions",
            json={
                "model": model_name,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": "قارن بين هاتين الصورتين: أوجه التشابه، الاختلافات، والملاحظات العامة."},
                            {"type": "image_url", "image_url": {"url": img1}},
                            {"type": "image_url", "image_url": {"url": img2}},
                        ],
                    }
                ],
                "temperature": 0.3,
                "max_tokens": 1500,
            },
            timeout=120,
        )
        response.raise_for_status()
        result = response.json()["choices"][0]["message"]["content"]
        return f"✅ مقارنة الصورتين:\n{'─' * 40}\n{result}"

    except Exception as e:
        logger.error(f"Image comparison error: {e}")
        return f"❌ خطأ في المقارنة: {str(e)}"


# تصدير قائمة الأدوات
VISION_TOOLS = [
    analyze_image,
    extract_text_from_image_vision,
    describe_image_scene,
    compare_images,
]
