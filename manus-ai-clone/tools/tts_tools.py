# ============================================================
# tools/tts_tools.py — أدوات تحويل النص إلى كلام (TTS)
# ============================================================
"""
أدوات تحويل النص إلى كلام:
- توليد صوت من نص بنماذج TTS مفتوحة المصدر
- دعم لغات متعددة بما فيها العربية
- حفظ المخرجات كملفات صوتية

النماذج الموصى بها (من الوثيقة):
- Kokoro (أعلى جودة، يدعم العربية عبر voices متعددة)
- Piper (سريع وخفيف، ممتاز للإنتاج)
- Coqui TTS (متعدد اللغات)
- gTTS (بسيط، يعتمد على Google Translate TTS — لا يتطلب GPU)

كلها تعمل محليًا دون الحاجة لخدمات سحابية مدفوعة.
"""

from langchain_core.tools import tool
from typing import Optional
import logging
import os

logger = logging.getLogger(__name__)


@tool
def generate_speech(
    text: str,
    output_path: str = "",
    language: str = "ar",
    voice: str = "",
    engine: str = "auto",
) -> str:
    """
    تحويل نص إلى كلام (ملف صوتي).

    Args:
        text: النص المراد تحويله إلى صوت
        output_path: مسار ملف الإخراج (افتراضي: data/tts_output.wav)
        language: لغة النص (ar, en, fr, es...)
        voice: اسم الصوت (اختياري — يعتمد على المحرك)
        engine: المحرك المطلوب (auto/kokoro/piper/gtts). افتراضي auto

    Returns:
        مسار الملف الصوتي المُنشأ أو رسالة خطأ
    """
    if not text.strip():
        return "❌ النص فارغ."

    # مسار الإخراج الافتراضي
    if not output_path:
        data_dir = os.getenv("DATA_DIR", "./data")
        os.makedirs(data_dir, exist_ok=True)
        output_path = os.path.join(data_dir, "tts_output.wav")

    # اختيار المحرك تلقائيًا
    if engine == "auto":
        for candidate in ["gtts", "kokoro", "piper"]:
            try:
                __import__(candidate if candidate != "gtts" else "gtts")
                engine = candidate
                break
            except ImportError:
                continue

    try:
        if engine == "gtts":
            return _generate_with_gtts(text, output_path, language)
        elif engine == "kokoro":
            return _generate_with_kokoro(text, output_path, voice, language)
        elif engine == "piper":
            return _generate_with_piper(text, output_path, voice, language)
        else:
            return (
                "❌ لا يوجد محرك TTS مثبّت.\n"
                "ثبّت أحد المحركات:\n"
                "  pip install gTTS  (الأبسط — يعمل فورًا)\n"
                "  pip install kokoro-onnx  (أعلى جودة)\n"
                "  pip install piper-tts  (سريع وخفيف)"
            )
    except Exception as e:
        logger.error(f"TTS error: {e}")
        return f"❌ خطأ في توليد الصوت: {str(e)}"


def _generate_with_gtts(text: str, output_path: str, language: str) -> str:
    """توليد الصوت باستخدام gTTS (Google Translate TTS)."""
    from gtts import gTTS

    # gTTS يستخدم رموز لغة مختلفة قليلًا
    lang_map = {"ar": "ar", "en": "en", "fr": "fr", "es": "es", "de": "de"}
    lang = lang_map.get(language, language)

    # gTTS يحفظ mp3، نحوّل المسار
    if not output_path.endswith(".mp3"):
        output_path = os.path.splitext(output_path)[0] + ".mp3"

    tts = gTTS(text=text, lang=lang, slow=False)
    tts.save(output_path)

    size = os.path.getsize(output_path)
    return (
        f"✅ تم توليد الصوت بنجاح (gTTS)!\n"
        f"📁 المسار: {output_path}\n"
        f"📊 الحجم: {size / 1024:.1f} KB\n"
        f"🌐 اللغة: {lang}"
    )


def _generate_with_kokoro(text: str, output_path: str, voice: str, language: str) -> str:
    """توليد الصوت باستخدام Kokoro ONNX."""
    from kokoro_onnx import Kokoro

    model_path = os.getenv("KOKORO_MODEL_PATH", "./data/models/kokoro-v1.0.onnx")
    voices_path = os.getenv("KOKORO_VOICES_PATH", "./data/models/voices-v1.0.bin")

    if not os.path.exists(model_path):
        return (
            "❌ نموذج Kokoro غير موجود.\n"
            f"المسار المتوقّع: {model_path}\n"
            "نزّل النموذج من: https://github.com/hexgrad/kokoro"
        )

    kokoro = Kokoro(model_path, voices_path)
    # اختيار صوت افتراضي حسب اللغة
    if not voice:
        voice = "af_heart" if language == "ar" else "af_heart"
        # Kokoro يدعم أصواتًا متعددة، يمكن تخصيصها

    samples, sample_rate = kokoro.create(text, voice=voice, speed=1.0)
    # حفظ كملف WAV
    import soundfile as sf
    sf.write(output_path, samples, sample_rate)

    size = os.path.getsize(output_path)
    return f"✅ تم توليد الصوت (Kokoro)! المسار: {output_path} ({size/1024:.1f} KB)"


def _generate_with_piper(text: str, output_path: str, voice: str, language: str) -> str:
    """توليد الصوت باستخدام Piper TTS."""
    import subprocess

    piper_path = os.getenv("PIPER_PATH", "piper")
    model_dir = os.getenv("PIPER_MODEL_DIR", "./data/models/piper")

    if not voice:
        # اختيار نموذج صوت افتراضي حسب اللغة
        voice_files = {
            "ar": "ar_JO-kareem-medium.onnx",
            "en": "en_US-lessac-medium.onnx",
            "fr": "fr_FR-siwis-medium.onnx",
        }
        voice = voice_files.get(language, voice_files["en"])

    voice_path = os.path.join(model_dir, voice)
    if not os.path.exists(voice_path):
        return (
            f"❌ نموذج صوت Piper غير موجود: {voice_path}\n"
            "نزّل النماذج من: https://github.com/rhasspy/piper/releases"
        )

    cmd = [piper_path, "--model", voice_path, "--output_file", output_path]
    proc = subprocess.run(cmd, input=text, text=True, capture_output=True, timeout=60)

    if proc.returncode != 0:
        return f"❌ فشل Piper: {proc.stderr}"

    size = os.path.getsize(output_path)
    return f"✅ تم توليد الصوت (Piper)! المسار: {output_path} ({size/1024:.1f} KB)"


@tool
def list_available_tts_voices(engine: str = "auto") -> str:
    """
    سرد الأصوات المتاحة لمحرك TTS.

    Args:
        engine: المحرك (auto/kokoro/piper/gtts)

    Returns:
        قائمة الأصوات المتاحة
    """
    try:
        if engine in ("auto", "gtts"):
            return (
                "🔊 gTTS يدعم جميع لغات Google Translate:\n"
                "  ar (العربية), en (الإنجليزية), fr (الفرنسية), "
                "es (الإسبانية), de (الألمانية), hi (الهندية), "
                "ja (اليابانية), zh (الصينية), ru (الروسية) وغيرها.\n"
                "ملاحظة: gTTS لا يدعم اختيار صوت محدد."
            )
        elif engine == "kokoro":
            return (
                "🔊 أصوات Kokoro المتاحة:\n"
                "  af_heart, af_bella, af_nicole, af_sky, af_sarah\n"
                "  am_adam, am_michael, am_ryan\n"
                "  bf_emma, bf_isabella, bm_george, bm_lewis\n"
                "(af = أنثى أمريكية, am = ذكر أمريكي, bf/bm = بريطانية)"
            )
        elif engine == "piper":
            model_dir = os.getenv("PIPER_MODEL_DIR", "./data/models/piper")
            if os.path.exists(model_dir):
                voices = [f for f in os.listdir(model_dir) if f.endswith(".onnx")]
                if voices:
                    return "🔊 نماذج Piper المتاحة:\n" + "\n".join(f"  • {v}" for v in voices)
            return f"❌ لا توجد نماذج Piper في: {model_dir}"
        return "❌ محرك غير معروف."
    except Exception as e:
        return f"❌ خطأ: {str(e)}"


# تصدير قائمة الأدوات
TTS_TOOLS = [
    generate_speech,
    list_available_tts_voices,
]
