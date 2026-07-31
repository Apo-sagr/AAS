# ============================================================
# tools/__init__.py — حزمة الأدوات الكاملة
# ============================================================
"""جميع أدوات Manus AI Clone"""

from .file_tools import FILE_TOOLS
from .shell_tools import SHELL_TOOLS
from .browser_tools import BROWSER_TOOLS
from .search_tools import SEARCH_TOOLS
from .deploy_tools import DEPLOY_TOOLS
from .message_tools import MESSAGE_TOOLS, get_pending_messages
from .codeact_tool import CODEACT_TOOLS

# أدوات قاعدة المعرفة المحلية الذكية (RAG)
from .knowledge_tools import KNOWLEDGE_TOOLS

# === أدوات جديدة (مرحلة التطوير) ===
# أدوات البحث المتقدم
from .advanced_search_tools import ADVANCED_SEARCH_TOOLS

# أدوات الإنتاجية والتواصل
from .productivity_tools import PRODUCTIVITY_TOOLS

# أدوات البيانات والتحليل والوسائط
from .data_tools import DATA_TOOLS

# أدوات RAG المحسّنة
from .advanced_rag_tools import ADVANCED_RAG_TOOLS

# === أدوات جديدة (مرحلة التطوير الثانية — من وثيقة الأدوات مفتوحة المصدر) ===

# أدوات YouTube (استخراج وتلخيص النصوص)
from .youtube_tools import YOUTUBE_TOOLS

# أدوات تحليل الصور بنماذج الرؤية (Qwen2.5-VL / LLaVA)
from .vision_tools import VISION_TOOLS

# أدوات تحويل النص إلى كلام (Kokoro / Piper / gTTS)
from .tts_tools import TTS_TOOLS

# أدوات Notion (إدارة الصفحات وقواعد البيانات)
from .notion_tools import NOTION_TOOLS

# أدوات Google Calendar (إدارة الأحداث)
from .calendar_tools import CALENDAR_TOOLS

# أدوات Excel و CSV (قراءة وتحويل)
from .excel_tools import EXCEL_TOOLS

# أدوات الإحصاءات المتقدمة وتنظيف البيانات
from .statistics_tools import STATISTICS_TOOLS

# أدوات تقييم جودة RAG (Ragas)
from .rag_evaluator import RAG_EVALUATOR_TOOLS

# أدوات الأمن السيبراني
from .security_tools import SECURITY_TOOLS
from .pentest_tools import PENTEST_TOOLS
from .mobile_security_tools import MOBILE_SECURITY_TOOLS
from .reversing_tools import REVERSING_TOOLS
from .api_security_tools import API_SECURITY_TOOLS

# جميع الأدوات مجتمعة (أساسية + قاعدة معرفة + أمنية)
ALL_TOOLS = (
    FILE_TOOLS + SHELL_TOOLS + BROWSER_TOOLS +
    SEARCH_TOOLS + DEPLOY_TOOLS + MESSAGE_TOOLS +
    CODEACT_TOOLS + KNOWLEDGE_TOOLS +
    ADVANCED_SEARCH_TOOLS + PRODUCTIVITY_TOOLS + DATA_TOOLS +
    ADVANCED_RAG_TOOLS +
    # أدوات المرحلة الثانية
    YOUTUBE_TOOLS + VISION_TOOLS + TTS_TOOLS +
    NOTION_TOOLS + CALENDAR_TOOLS + EXCEL_TOOLS +
    STATISTICS_TOOLS + RAG_EVALUATOR_TOOLS
)

# الأدوات الأمنية منفصلة (تُحمّل عند الحاجة)
# ملاحظة: بعض أدوات الأمن تُصدَّر كـ dict وليس list، لذا نوحّدها
SECURITY_ALL_TOOLS = (
    list(SECURITY_TOOLS.values()) + list(PENTEST_TOOLS.values()) +
    list(MOBILE_SECURITY_TOOLS.values()) + list(REVERSING_TOOLS) +
    list(API_SECURITY_TOOLS.values())
)

# جميع الأدوات بما فيها الأمنية
ALL_TOOLS_WITH_SECURITY = ALL_TOOLS + SECURITY_ALL_TOOLS

# عدد الأدوات
TOOL_COUNT = len(ALL_TOOLS)
SECURITY_TOOL_COUNT = len(SECURITY_ALL_TOOLS)
TOTAL_TOOL_COUNT = len(ALL_TOOLS_WITH_SECURITY)

__all__ = [
    # الأدوات الأساسية
    "FILE_TOOLS", "SHELL_TOOLS", "BROWSER_TOOLS",
    "SEARCH_TOOLS", "DEPLOY_TOOLS", "MESSAGE_TOOLS",
    "CODEACT_TOOLS", "ALL_TOOLS", "TOOL_COUNT",
    "get_pending_messages",
    # أدوات قاعدة المعرفة المحلية
    "KNOWLEDGE_TOOLS",
    # أدوات جديدة
    "ADVANCED_SEARCH_TOOLS",
    "PRODUCTIVITY_TOOLS",
    "DATA_TOOLS",
    # أدوات RAG المحسّنة
    "ADVANCED_RAG_TOOLS",
    # أدوات المرحلة الثانية
    "YOUTUBE_TOOLS",
    "VISION_TOOLS",
    "TTS_TOOLS",
    "NOTION_TOOLS",
    "CALENDAR_TOOLS",
    "EXCEL_TOOLS",
    "STATISTICS_TOOLS",
    "RAG_EVALUATOR_TOOLS",
    # الأدوات الأمنية
    "SECURITY_TOOLS", "PENTEST_TOOLS",
    "MOBILE_SECURITY_TOOLS", "REVERSING_TOOLS",
    "SECURITY_ALL_TOOLS", "ALL_TOOLS_WITH_SECURITY",
    "SECURITY_TOOL_COUNT", "TOTAL_TOOL_COUNT",
]
