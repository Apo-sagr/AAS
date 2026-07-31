# ============================================================
# config/settings.py — إعدادات النظام الكاملة
# ============================================================
"""جميع إعدادات المشروع في مكان واحد"""

import os
from pathlib import Path
from dotenv import load_dotenv

# تحميل متغيرات البيئة
load_dotenv()

# --- مسارات المشروع ---
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
LOGS_DIR = BASE_DIR / "logs"
TMP_DIR = BASE_DIR / "tmp"

# إنشاء المجلدات إن لم تكن موجودة
for d in [DATA_DIR, LOGS_DIR, TMP_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# --- إعدادات LLM ---
class LLMConfig:
    """
    إعدادات نماذج اللغة

    الافتراضي: LM Studio (خادم محلي على المنفذ 1234).
    يتم اكتشاف LM Studio تلقائياً عند بدء التشغيل. إذا لم يكن متاحاً
    ينتقل النظام تلقائياً إلى المزود التالي المتاح (Ollama -> OpenAI -> Anthropic).
    """
    # المزود الأساسي: "lmstudio", "openai", "anthropic", "local", "ollama"
    # افتراضي: "lmstudio" - يكتشف LM Studio تلقائياً
    PROVIDER = os.getenv("LLM_PROVIDER", "lmstudio")

    # OpenAI
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
    OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o")

    # Anthropic
    ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
    ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-3-5-sonnet-20241022")

    # LM Studio (افتراضي - خادم محلي OpenAI-compatible على المنفذ 1234)
    LMSTUDIO_BASE_URL = os.getenv("LMSTUDIO_BASE_URL", "http://localhost:1234/v1")
    LMSTUDIO_API_KEY = os.getenv("LMSTUDIO_API_KEY", "lm-studio")
    LMSTUDIO_MODEL = os.getenv("LMSTUDIO_MODEL", "")  # فارغ = اكتشاف تلقائي من /v1/models
    LMSTUDIO_TIMEOUT = float(os.getenv("LMSTUDIO_TIMEOUT", "30"))

    # محلي عام (vLLM / Ollama / llama.cpp - أي خادم OpenAI-compatible)
    LOCAL_BASE_URL = os.getenv("LOCAL_LLM_BASE_URL", "http://localhost:8000/v1")
    LOCAL_MODEL = os.getenv("LOCAL_LLM_MODEL", "Qwen/Qwen2.5-72B-Instruct")

    # درجة الحرارة
    TEMPERATURE = 0.0
    MAX_TOKENS = 4096

    # التبديل التلقائي: إذا فشل المزود الأساسي، جرّب التالي تلقائياً
    AUTO_FALLBACK = os.getenv("LLM_AUTO_FALLBACK", "true").lower() == "true"

# --- إعدادات البيئة المعزولة ---
class SandboxConfig:
    """إعدادات البيئة المعزولة (Sandbox)"""
    # المزود: "e2b" أو "docker" أو "local"
    PROVIDER = os.getenv("SANDBOX_PROVIDER", "docker")

    # E2B
    E2B_API_KEY = os.getenv("E2B_API_KEY", "")
    E2B_TEMPLATE = os.getenv("E2B_TEMPLATE", "code-interpreter")

    # Docker
    DOCKER_IMAGE = os.getenv("SANDBOX_DOCKER_IMAGE", "manus-sandbox:latest")
    DOCKER_TIMEOUT = int(os.getenv("SANDBOX_TIMEOUT", "300"))

    # بيئة التشغيل
    WORK_DIR = "/home/ubuntu"
    PYTHON_VERSION = "3.11"
    NODE_VERSION = "20"


# --- إعدادات المعرفة والذاكرة ---
class MemoryConfig:
    """إعدادات الذاكرة والمعرفة"""
    # ChromaDB
    CHROMA_PERSIST_DIR = os.getenv("CHROMA_PERSIST_DIR", str(DATA_DIR / "chroma"))
    CHROMA_COLLECTION = os.getenv("CHROMA_COLLECTION_NAME", "manus_knowledge")

    # Zep
    ZEP_URL = os.getenv("ZEP_API_URL", "http://localhost:8000")
    ZEP_KEY = os.getenv("ZEP_API_KEY", "")

    # PostgreSQL
    DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://manus:manus@localhost:5432/manus_db")


# --- إعدادات المتصفح ---
class BrowserConfig:
    """إعدادات المتصفح"""
    HEADLESS = True
    BROWSER_TYPE = "chromium"
    VIEWPORT_WIDTH = 1280
    VIEWPORT_HEIGHT = 720
    USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"
    TIMEOUT = 30000  # 30 ثانية


# --- إعدادات API ---
class APIConfig:
    """إعدادات واجهة API"""
    HOST = os.getenv("API_HOST", "0.0.0.0")
    PORT = int(os.getenv("API_PORT", "8000"))
    CORS_ORIGINS = ["*"]
    WEBSOCKET_PATH = "/ws"


# --- إعدادات عامة ---
class GeneralConfig:
    """إعدادات عامة"""
    MAX_ITERATIONS = int(os.getenv("MAX_ITERATIONS", "50"))


# --- إعدادات أدوات الأمن السيبراني ---
class SecurityToolsConfig:
    """
    إعدادات أدوات الأمن السيبراني
    """
    SECURITY_TOOLS_ENABLED = os.getenv("SECURITY_TOOLS_ENABLED", "true").lower() == "true"

    NMAP_PATH = os.getenv("NMAP_PATH", "nmap")
    NMAP_TIMEOUT = int(os.getenv("NMAP_TIMEOUT", "300"))
    NUCLEI_PATH = os.getenv("NUCLEI_PATH", "nuclei")
    GOBUSTER_PATH = os.getenv("GOBUSTER_PATH", "gobuster")
    GOBUSTER_WORDLIST = os.getenv("GOBUSTER_WORDLIST", "/usr/share/wordlists/dirb/common.txt")
    NIKTO_PATH = os.getenv("NIKTO_PATH", "nikto")
    SQLMAP_PATH = os.getenv("SQLMAP_PATH", "sqlmap")

    MOBSF_URL = os.getenv("MOBSF_URL", "http://localhost:8000")
    MOBSF_API_KEY = os.getenv("MOBSF_API_KEY", "")

    GHIDRA_MCP_HOST = os.getenv("GHIDRA_MCP_HOST", "localhost")
    GHIDRA_MCP_PORT = int(os.getenv("GHIDRA_MCP_PORT", "8080"))
    IDA_MCP_HOST = os.getenv("IDA_MCP_HOST", "localhost")
    IDA_MCP_PORT = int(os.getenv("IDA_MCP_PORT", "13337"))

    FRIDA_ENABLED = os.getenv("FRIDA_ENABLED", "false").lower() == "true"

    AAPT_PATH = os.getenv("AAPT_PATH", "aapt")
    JADX_PATH = os.getenv("JADX_PATH", "jadx")
    APKTOOL_PATH = os.getenv("APKTOOL_PATH", "apktool")

    PIP_AUDIT_PATH = os.getenv("PIP_AUDIT_PATH", "pip-audit")
    SAFETY_PATH = os.getenv("SAFETY_PATH", "safety")

    SECURITY_CHROMA_DIR = os.getenv("SECURITY_CHROMA_DIR", str(DATA_DIR / "chroma_security"))
    SECURITY_CHROMA_COLLECTION = os.getenv("SECURITY_CHROMA_COLLECTION", "security_knowledge")

    SECURITY_AGENTS_ENABLED = os.getenv("SECURITY_AGENTS_ENABLED", "true").lower() == "true"
    MAX_FILE_SIZE_MB = int(os.getenv("MAX_FILE_SIZE_MB", "10"))
    DEBUG = os.getenv("DEBUG", "true").lower() == "true"
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")


# ============================================================
# إعدادات الأدوات الجديدة (v2.0 enhancements)
# ============================================================

# --- إعدادات YouTube ---
class YouTubeConfig:
    """
    إعدادات أدوات YouTube
    
    تستخدم youtube-transcript-api لاستخراج النصوص،
    و LM Studio للتلخيص. لا تحتاج مفتاح API.
    """
    # اللغة الافتراضية لاستخراج النصوص
    DEFAULT_LANGUAGE = os.getenv("YOUTUBE_DEFAULT_LANGUAGE", "ar")
    # الحد الأقصى لطول التلخيص (كلمات)
    MAX_SUMMARY_LENGTH = int(os.getenv("YOUTUBE_MAX_SUMMARY_LENGTH", "500"))
    # حفظ النصوص المؤقتة
    TRANSCRIPT_DIR = os.getenv("YOUTUBE_TRANSCRIPT_DIR", str(TMP_DIR / "youtube"))


# --- إعدادات الرؤية الحاسوبية (Vision) ---
class VisionConfig:
    """
    إعدادات تحليل الصور عبر نماذج الرؤية
    
    يدعم Qwen2.5-VL و LLaVA عبر LM Studio.
    """
    # اسم نموذج الرؤية في LM Studio (فارغ = اكتشاف تلقائي)
    VISION_MODEL = os.getenv("VISION_MODEL", "")
    # مستوى التفاصيل الافتراضي: "low", "high"
    DEFAULT_DETAIL_LEVEL = os.getenv("VISION_DEFAULT_DETAIL", "high")
    # الحد الأقصى لحجم الصورة (ميجابايت)
    MAX_IMAGE_SIZE_MB = float(os.getenv("VISION_MAX_IMAGE_SIZE_MB", "10"))
    # الدقة القصوى للصورة قبل الإرسال
    MAX_IMAGE_DIMENSION = int(os.getenv("VISION_MAX_IMAGE_DIMENSION", "2048"))


# --- إعدادات تحويل النص إلى صوت (TTS) ---
class TTSConfig:
    """
    إعدادات تحويل النص إلى صوت
    
    المحركات المدعومة: Kokoro, Piper, gTTS
    """
    # المحرك الافتراضي: "auto", "kokoro", "piper", "gtts"
    DEFAULT_ENGINE = os.getenv("TTS_DEFAULT_ENGINE", "auto")
    
    # Kokoro
    KOKORO_MODEL_PATH = os.getenv("KOKORO_MODEL_PATH", str(DATA_DIR / "models" / "kokoro"))
    KOKORO_VOICES_PATH = os.getenv("KOKORO_VOICES_PATH", str(DATA_DIR / "models" / "kokoro" / "voices"))
    KOKORO_DEFAULT_VOICE = os.getenv("KOKORO_DEFAULT_VOICE", "af_heart")
    
    # Piper
    PIPER_PATH = os.getenv("PIPER_PATH", "piper")
    PIPER_MODEL_DIR = os.getenv("PIPER_MODEL_DIR", str(DATA_DIR / "models" / "piper"))
    PIPER_DEFAULT_VOICE = os.getenv("PIPER_DEFAULT_VOICE", "ar_JO-kareem-low")
    
    # gTTS
    GTTS_DEFAULT_LANG = os.getenv("GTTS_DEFAULT_LANG", "ar")
    
    # مجلد الإخراج الافتراضي
    OUTPUT_DIR = os.getenv("TTS_OUTPUT_DIR", str(TMP_DIR / "tts"))


# --- إعدادات Notion ---
class NotionConfig:
    """
    إعدادات تكامل Notion API
    
    يتطلب رمز وصول من https://www.notion.so/my-integrations
    """
    # رمز الوصول (Token)
    TOKEN = os.getenv("NOTION_TOKEN", "")
    # إصدار API
    API_VERSION = os.getenv("NOTION_API_VERSION", "2022-06-28")
    # الحد الأقصى لعدد النتائج
    MAX_PAGE_SIZE = int(os.getenv("NOTION_MAX_PAGE_SIZE", "100"))


# --- إعدادات Google Calendar ---
class CalendarConfig:
    """
    إعدادات تكامل Google Calendar API
    
    يتطلب ملف بيانات اعتماد OAuth 2.0 من Google Cloud Console.
    """
    # مسار ملف بيانات الاعتماد (credentials.json)
    CREDENTIALS_FILE = os.getenv("GOOGLE_CREDENTIALS_FILE", str(DATA_DIR / "google_credentials.json"))
    # مسار رمز OAuth المحفوظ
    TOKEN_FILE = os.getenv("GOOGLE_TOKEN_FILE", str(DATA_DIR / "google_token.json"))
    # المنطقة الزمنية الافتراضية
    TIMEZONE = os.getenv("CALENDAR_TIMEZONE", "Asia/Riyadh")
    # عدد الأحداث الافتراضي
    DEFAULT_MAX_RESULTS = int(os.getenv("CALENDAR_DEFAULT_MAX_RESULTS", "10"))
    # نطاقات الصلاحيات
    SCOPES = [
        "https://www.googleapis.com/auth/calendar",
        "https://www.googleapis.com/auth/calendar.events",
    ]


# --- إعدادات Embeddings ---
class EmbeddingConfig:
    """
    إعدادات نماذج التضمين (Embeddings)
    
    يدعم نماذج متعددة مع سلسلة احتياطية:
    1. BAAI/bge-m3 (الأفضل للعربية)
    2. paraphrase-multilingual-MiniLM-L12-v2 (الافتراضي)
    3. all-MiniLM-L6-v2 (الأخف)
    """
    # النموذج الافتراضي
    MODEL = os.getenv("EMBEDDING_MODEL", "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")
    # أبعاد التضمين (0 = اكتشاف تلقائي)
    DIMENSION = int(os.getenv("EMBEDDING_DIM", "0"))
    # نموذج BGE-M3 (الموصى به للعربية)
    BGE_M3_MODEL = os.getenv("BGE_M3_MODEL", "BAAI/bge-m3")
    # نموذج إعادة الترتيب
    RERANKER_MODEL = os.getenv("RERANKER_MODEL", "BAAI/bge-reranker-v2-m3")
    # مجلد تخزين النماذج
    CACHE_DIR = os.getenv("EMBEDDING_CACHE_DIR", str(DATA_DIR / "models" / "embeddings"))
    # استخدام GPU إن توفر
    USE_GPU = os.getenv("EMBEDDING_USE_GPU", "false").lower() == "true"


# --- إعدادات تقييم RAG ---
class RAGEvalConfig:
    """
    إعدادات تقييم جودة RAG باستخدام Ragas
    
    المقاييس المدعومة: faithfulness, answer_relevancy,
    context_precision, context_recall
    """
    # المقاييس الافتراضية
    DEFAULT_METRICS = os.getenv(
        "RAG_EVAL_METRICS",
        "faithfulness,answer_relevancy,context_precision,context_recall"
    )
    # عدد الأسئلة الافتراضي لتوليد مجموعة اختبار
    DEFAULT_NUM_QUESTIONS = int(os.getenv("RAG_EVAL_NUM_QUESTIONS", "5"))
    # استخدام LM Studio للتقييم
    LLM_BASE_URL = os.getenv("RAG_EVAL_LLM_BASE_URL", LLMConfig.LMSTUDIO_BASE_URL)


# --- إعدادات Deep Research ---
class DeepResearchConfig:
    """
    إعدادات البحث العميق (GPT Researcher)
    
    تكامل مع gpt-researcher للبحوث الشاملة،
    مع آلية احتياطية باستخدام DuckDuckGo + LLM.
    """
    # تفعيل GPT Researcher
    ENABLED = os.getenv("DEEP_RESEARCH_ENABLED", "false").lower() == "true"
    # نوع التقرير: "research_report", "resource_report", "outline_report"
    REPORT_TYPE = os.getenv("DEEP_RESEARCH_REPORT_TYPE", "research_report")
    # نوع الباحث: "basic", "instant"
    RESEARCHER_TYPE = os.getenv("DEEP_RESEARCH_TYPE", "basic")
    # عدد المصادر
    MAX_SOURCES = int(os.getenv("DEEP_RESEARCH_MAX_SOURCES", "20"))
    # اللغة الافتراضية
    LANGUAGE = os.getenv("DEEP_RESEARCH_LANGUAGE", "ar")


# --- إعدادات ذاكرة الوكيل (Agent Memory) ---
class AgentMemoryConfig:
    """
    إعدادات ذاكرة الوكيل المعززة (Mem0)
    
    ذاكرة طويلة الأمد للوكلاء مع بحث دلالي.
    """
    # تفعيل Mem0
    ENABLED = os.getenv("AGENT_MEMORY_ENABLED", "true").lower() == "true"
    # المزود: "mem0", "local"
    PROVIDER = os.getenv("AGENT_MEMORY_PROVIDER", "local")
    # عدد الذكريات المسترجعة
    TOP_K = int(os.getenv("AGENT_MEMORY_TOP_K", "5"))
    # مسار قاعدة البيانات المحلية
    LOCAL_DB_PATH = os.getenv("AGENT_MEMORY_DB_PATH", str(DATA_DIR / "agent_memory.db"))


# --- إعدادات Redis Cache ---
class RedisCacheConfig:
    """
    إعدادات التخزين المؤقت Redis
    
    تخزين مؤقت ذكي لاستدعاءات LLM والنتائج المتكررة.
    """
    # تفعيل Redis
    ENABLED = os.getenv("REDIS_CACHE_ENABLED", "false").lower() == "true"
    # عنوان Redis
    URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    # مدة الصلاحية الافتراضية (ثوانٍ) — ساعة واحدة
    DEFAULT_TTL = int(os.getenv("REDIS_CACHE_TTL", "3600"))
    # البادئة الافتراضية للمفاتيح
    KEY_PREFIX = os.getenv("REDIS_CACHE_PREFIX", "manus:")
    # تفعيل الإحصائيات
    TRACK_STATS = os.getenv("REDIS_CACHE_STATS", "true").lower() == "true"
