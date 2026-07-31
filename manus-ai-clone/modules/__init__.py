"""
Modules Package — وحدات الذكاء
==============================
تجمع جميع وحدات الذكاء في مكان واحد:
- PlannerModule: وحدة التخطيط
- KnowledgeModule: وحدة المعرفة (RAG عبر ChromaDB)
- DatasourceModule: وحدة مصادر البيانات (MCP)
- TodoTracker: نظام تتبع المهام
- CodeActEngine: محرك تنفيذ الكود الديناميكي
- MemoryManager: إدارة الذاكرة قصيرة وطويلة المدى
- SecurityKnowledgeModule: وحدة المعرفة الأمنية (OWASP, CWE, MITRE ATT&CK)
"""

from .planner import PlannerModule, PLANNER_SYSTEM_PROMPT
from .knowledge import KnowledgeModule, DEFAULT_KNOWLEDGE
from .datasource import DatasourceModule, AVAILABLE_PROVIDERS
from .todo_tracker import TodoTracker, TodoItem
from .codeact import CodeActEngine
from .memory import MemoryManager, ShortTermMemory, LongTermMemory

# الوحدة الأمنية
from .security_knowledge import SecurityKnowledgeModule, SECURITY_KNOWLEDGE_BASE

# === وحدات جديدة (مرحلة التطوير الثانية) ===

# إدارة نماذج التضمين (Embeddings)
from .embeddings import (
    EmbeddingManager,
    DEFAULT_EMBEDDING_MODEL,
    BGE_M3_MODEL,
    SUPPORTED_EMBEDDING_MODELS,
    get_embedding_manager,
    list_supported_embedding_models,
    upgrade_to_bge_m3,
)

# البحث العميق (تكامل GPT Researcher)
from .deep_research import DeepResearchModule, get_deep_research_module

# إدارة ذاكرة الوكلاء المحسّنة (Mem0)
from .agent_memory import AgentMemory, get_agent_memory

# التخزين المؤقت عبر Redis
from .redis_cache import RedisCache, get_redis_cache, cached_llm_call

# وحدة RAG المحسّنة (Hybrid Search + Reranking)
from .advanced_rag import AdvancedRAG

# المراقبة (Langfuse)
from .monitoring import Monitor

# تحسينات البنية
from .architecture_enhancements import (
    SmartModelSelector,
    ResponseCache,
    ParallelExecutor,
    UnifiedLLMClient,
)

__all__ = [
    "PlannerModule",
    "PLANNER_SYSTEM_PROMPT",
    "KnowledgeModule",
    "DEFAULT_KNOWLEDGE",
    "DatasourceModule",
    "AVAILABLE_PROVIDERS",
    "TodoTracker",
    "TodoItem",
    "CodeActEngine",
    "MemoryManager",
    "ShortTermMemory",
    "LongTermMemory",
    # الوحدة الأمنية
    "SecurityKnowledgeModule",
    "SECURITY_KNOWLEDGE_BASE",
    # وحدات المرحلة الثانية
    "EmbeddingManager",
    "DEFAULT_EMBEDDING_MODEL",
    "BGE_M3_MODEL",
    "SUPPORTED_EMBEDDING_MODELS",
    "get_embedding_manager",
    "list_supported_embedding_models",
    "upgrade_to_bge_m3",
    "DeepResearchModule",
    "get_deep_research_module",
    "AgentMemory",
    "get_agent_memory",
    "RedisCache",
    "get_redis_cache",
    "cached_llm_call",
    "AdvancedRAG",
    "Monitor",
    "SmartModelSelector",
    "ResponseCache",
    "ParallelExecutor",
    "UnifiedLLMClient",
]
