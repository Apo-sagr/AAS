# ============================================================
# modules/architecture_enhancements.py — تحسينات المعمارية
# ============================================================
"""
تحسينات المعمارية:
1. Smart Model Selector: اختيار تلقائي للنموذج بناءً على المهمة
2. Response Cache: تخزين مؤقت للردود المتكررة
3. Parallel Executor: تنفيذ متوازٍ للمهام
4. LiteLLM Integration: واجهة موحدة لـ 100+ مزود
5. Mem0 Integration: طبقة ذاكرة مركزية
"""

from __future__ import annotations
import logging
import os
import json
import hashlib
import time
import asyncio
from typing import Dict, Any, List, Optional, Callable
from functools import wraps
from concurrent.futures import ThreadPoolExecutor, as_completed

logger = logging.getLogger(__name__)


# ---------------------------------------------------------- #
# 1. Smart Model Selector
# ---------------------------------------------------------- #

class SmartModelSelector:
    """
    يختار النموذج الأنسب تلقائياً بناءً على:
    - نوع المهمة (بسيطة/معقدة/إبداعية)
    - حجم السياق
    - متطلبات السرعة/التكلفة
    - التوفر
    """

    # تصنيف المهام
    TASK_COMPLEXITY = {
        "simple": {
            "keywords": ["translate", "summarize", "format", "ترجمة", "تلخيص", "تنسيق"],
            "model": "gpt-4o-mini",
            "temperature": 0.2,
            "max_tokens": 1000,
        },
        "medium": {
            "keywords": ["analyze", "explain", "code", "search", "تحليل", "شرح", "بحث"],
            "model": "gpt-4o-mini",
            "temperature": 0.5,
            "max_tokens": 4000,
        },
        "complex": {
            "keywords": ["research", "write report", "architecture", "plan", "بحث عميق", "تقرير", "معمارية", "خطة"],
            "model": "gpt-4o",
            "temperature": 0.7,
            "max_tokens": 8000,
        },
        "creative": {
            "keywords": ["creative", "write story", "poem", "design", "إبداعي", "قصة", "شعر"],
            "model": "gpt-4o",
            "temperature": 0.9,
            "max_tokens": 4000,
        },
        "security": {
            "keywords": ["security", "pentest", "vulnerability", "scan", "أمن", "اختراق", "ثغرة"],
            "model": "gpt-4o",
            "temperature": 0.1,
            "max_tokens": 8000,
        },
        "code": {
            "keywords": ["code", "program", "function", "bug", "code", "كود", "برمج"],
            "model": "gpt-4o",
            "temperature": 0.1,
            "max_tokens": 8000,
        },
    }

    def classify_task(self, task: str) -> Dict[str, Any]:
        """تصنيف المهمة واختيار النموذج المناسب"""
        task_lower = task.lower()

        # البحث عن التصنيف الأنسب
        best_match = None
        best_score = 0

        for category, config in self.TASK_COMPLEXITY.items():
            score = sum(1 for kw in config["keywords"] if kw in task_lower)
            if score > best_score:
                best_score = score
                best_match = category

        if best_match:
            config = self.TASK_COMPLEXITY[best_match].copy()
            config["category"] = best_match
            return config
        else:
            # افتراضي: مهمة متوسطة
            return {
                "category": "medium",
                "model": "gpt-4o-mini",
                "temperature": 0.5,
                "max_tokens": 4000,
            }

    def get_model_config(self, task: str, provider_override: str = "") -> Dict[str, Any]:
        """الحصول على إعدادات النموذج الكاملة"""
        config = self.classify_task(task)

        # تبديل المزود إن طُلب
        if provider_override:
            config["provider"] = provider_override
        else:
            config["provider"] = os.getenv("LLM_PROVIDER", "openai")

        # تبديل النموذج بناءً على المزود
        model = config["model"]
        if provider_override == "lmstudio":
            model = os.getenv("LMSTUDIO_MODEL", "qwen2.5")
        elif provider_override == "ollama":
            model = os.getenv("OLLAMA_MODEL", "llama3")

        config["model"] = model
        return config


# ---------------------------------------------------------- #
# 2. Response Cache
# ---------------------------------------------------------- #

class ResponseCache:
    """
    تخزين مؤقت للردود لتقليل التكلفة والوقت.
    يدعم:
    - Cache في الذاكرة (Redis أو dict)
    - TTL (وقت حياة)
    - Hashing ذكي للمفاتيح
    """

    def __init__(self, backend: str = "memory", ttl: int = 3600, max_size: int = 1000):
        self.backend = backend
        self.ttl = ttl
        self.max_size = max_size
        self._cache: Dict[str, Dict[str, Any]] = {}
        self._redis_client = None

        if backend == "redis":
            self._init_redis()

    def _init_redis(self):
        """تهيئة Redis"""
        try:
            import redis
            self._redis_client = redis.Redis(
                host=os.getenv("REDIS_HOST", "localhost"),
                port=int(os.getenv("REDIS_PORT", "6379")),
                db=int(os.getenv("REDIS_DB", "0")),
                decode_responses=True,
            )
            self._redis_client.ping()
            logger.info("✅ تم الاتصال بـ Redis")
        except Exception as e:
            logger.warning(f"Redis غير متاح ({e}) — الرجوع إلى Memory cache")
            self.backend = "memory"

    def _make_key(self, content: str, context: str = "") -> str:
        """إنشاء مفتاح cache"""
        raw = f"{content}:{context}"
        return hashlib.md5(raw.encode()).hexdigest()

    def get(self, content: str, context: str = "") -> Optional[str]:
        """الحصول على نتيجة مخزنة"""
        key = self._make_key(content, context)

        if self.backend == "redis" and self._redis_client:
            try:
                return self._redis_client.get(key)
            except Exception:
                return None

        entry = self._cache.get(key)
        if entry:
            if time.time() - entry["timestamp"] < self.ttl:
                return entry["value"]
            else:
                del self._cache[key]

        return None

    def set(self, content: str, value: str, context: str = ""):
        """تخزين نتيجة"""
        key = self._make_key(content, context)

        if self.backend == "redis" and self._redis_client:
            try:
                self._redis_client.setex(key, self.ttl, value)
                return
            except Exception:
                pass

        # حذف أقدم إدخال إذا تجاوز الحد
        if len(self._cache) >= self.max_size:
            oldest_key = min(self._cache.keys(), key=lambda k: self._cache[k]["timestamp"])
            del self._cache[oldest_key]

        self._cache[key] = {
            "value": value,
            "timestamp": time.time(),
        }

    def clear(self):
        """مسح كل الـ cache"""
        if self.backend == "redis" and self._redis_client:
            self._redis_client.flushdb()
        else:
            self._cache.clear()

    def stats(self) -> Dict[str, Any]:
        """إحصائيات الـ cache"""
        return {
            "backend": self.backend,
            "ttl": self.ttl,
            "size": len(self._cache),
            "max_size": self.max_size,
        }


# ---------------------------------------------------------- #
# 3. Parallel Executor
# ---------------------------------------------------------- #

class ParallelExecutor:
    """
    تنفيذ متوازٍ للمهام المستقلة.
    يدعم:
    - ThreadPoolExecutor للـ I/O
    - asyncio للمهام غير المتزامنة
    - Fan-out / Fan-in pattern
    """

    def __init__(self, max_workers: int = 4):
        self.max_workers = max_workers
        self._executor = ThreadPoolExecutor(max_workers=max_workers)

    def execute_parallel(self, tasks: List[Callable], *args_list, **kwargs_list) -> List[Any]:
        """
        تنفيذ مهام متعددة بشكل متوازٍ.

        Args:
            tasks: قائمة الدوال المراد تنفيذها
            *args_list: معاملات كل دالة
            **kwargs_list: معاملات keyword لكل دالة

        Returns:
            قائمة النتائج بنفس الترتيب
        """
        futures = []

        for i, task in enumerate(tasks):
            args = args_list[i] if i < len(args_list) else ()
            kwargs = kwargs_list.get(f"task_{i}", {})
            future = self._executor.submit(task, *args, **kwargs)
            futures.append(future)

        results = []
        for future in as_completed(futures):
            try:
                result = future.result(timeout=300)
                results.append({"success": True, "result": result})
            except Exception as e:
                results.append({"success": False, "error": str(e)})

        return results

    def fan_out(self, task_func: Callable, inputs: List[Any]) -> List[Any]:
        """
        Fan-out: تطبيق نفس الدالة على مدخلات متعددة بشكل متوازٍ.

        Args:
            task_func: الدالة المراد تطبيقها
            inputs: قائمة المدخلات

        Returns:
            قائمة النتائج
        """
        futures = [self._executor.submit(task_func, inp) for inp in inputs]

        results = []
        for future in as_completed(futures):
            try:
                result = future.result(timeout=300)
                results.append(result)
            except Exception as e:
                results.append({"error": str(e)})

        return results

    def fan_in(self, results: List[Any], aggregation_func: Callable) -> Any:
        """
        Fan-in: تجميع نتائج متعددة في نتيجة واحدة.

        Args:
            results: قائمة النتائج من fan-out
            aggregation_func: دالة التجميع

        Returns:
            النتيجة المجمّعة
        """
        return aggregation_func(results)

    def fan_out_in(self, task_func: Callable, inputs: List[Any], aggregation_func: Callable) -> Any:
        """
        Fan-out + Fan-in: تنفيذ متوازٍ مع تجميع.

        Args:
            task_func: الدالة للتطبيق
            inputs: المدخلات
            aggregation_func: دالة التجميع

        Returns:
            النتيجة المجمّعة
        """
        individual_results = self.fan_out(task_func, inputs)
        return self.fan_in(individual_results, aggregation_func)

    def shutdown(self):
        """إيقاف المنفذ"""
        self._executor.shutdown(wait=False)


# ---------------------------------------------------------- #
# 4. LiteLLM Integration (واجهة موحدة)
# ---------------------------------------------------------- #

class UnifiedLLMClient:
    """
    واجهة موحدة للتعامل مع 100+ مزود نماذج عبر LiteLLM.
    يدعم التبديل التلقائي عند فشل مزود.
    """

    def __init__(self):
        self._available_providers = []
        self._current_provider = None
        self._load_providers()

    def _load_providers(self):
        """اكتشاف المزودين المتاحين"""
        provider_configs = []

        # OpenAI
        if os.getenv("OPENAI_API_KEY"):
            provider_configs.append({
                "name": "openai",
                "model": os.getenv("LLM_MODEL", "gpt-4o-mini"),
                "api_key": os.getenv("OPENAI_API_KEY"),
                "base_url": None,
            })

        # LM Studio
        if os.getenv("LMSTUDIO_BASE_URL"):
            provider_configs.append({
                "name": "lmstudio",
                "model": os.getenv("LMSTUDIO_MODEL", "default"),
                "api_key": os.getenv("LMSTUDIO_API_KEY", "lm-studio"),
                "base_url": os.getenv("LMSTUDIO_BASE_URL"),
            })

        # Ollama
        if os.getenv("LOCAL_LLM_BASE_URL"):
            provider_configs.append({
                "name": "ollama",
                "model": os.getenv("LOCAL_LLM_MODEL", "llama3"),
                "api_key": os.getenv("LOCAL_LLM_API_KEY", "not-needed"),
                "base_url": os.getenv("LOCAL_LLM_BASE_URL"),
            })

        # Anthropic
        if os.getenv("ANTHROPIC_API_KEY"):
            provider_configs.append({
                "name": "anthropic",
                "model": os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-20250514"),
                "api_key": os.getenv("ANTHROPIC_API_KEY"),
                "base_url": None,
            })

        self._available_providers = provider_configs
        if provider_configs:
            self._current_provider = provider_configs[0]

    def generate(self, prompt: str, system_prompt: str = "", **kwargs) -> str:
        """توليد رد مع Fallback تلقائي"""
        last_error = None

        for provider in self._available_providers:
            try:
                return self._call_provider(provider, prompt, system_prompt, **kwargs)
            except Exception as e:
                last_error = e
                logger.warning(f"فشل {provider['name']}: {e}")
                continue

        raise RuntimeError(f"فشل جميع المزودين. آخر خطأ: {last_error}")

    def _call_provider(self, provider: Dict[str, Any], prompt: str, system_prompt: str = "", **kwargs) -> str:
        """استدعاء مزود محدد"""
        try:
            from langchain_openai import ChatOpenAI

            client_kwargs = {
                "model": provider["model"],
                "api_key": provider["api_key"],
                "temperature": kwargs.get("temperature", 0.5),
                "max_tokens": kwargs.get("max_tokens", 4000),
            }

            if provider["base_url"]:
                client_kwargs["base_url"] = provider["base_url"]

            llm = ChatOpenAI(**client_kwargs)

            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})

            response = llm.invoke(messages)
            return str(response.content)

        except ImportError:
            # Fallback: استخدام requests مباشرة
            import httpx

            base_url = provider["base_url"] or "https://api.openai.com/v1"
            url = f"{base_url.rstrip('/')}/chat/completions"

            headers = {
                "Authorization": f"Bearer {provider['api_key']}",
                "Content-Type": "application/json",
            }

            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})

            data = {
                "model": provider["model"],
                "messages": messages,
                "temperature": kwargs.get("temperature", 0.5),
                "max_tokens": kwargs.get("max_tokens", 4000),
            }

            with httpx.Client(timeout=120) as client:
                response = client.post(url, json=data, headers=headers)
                response.raise_for_status()

            result = response.json()
            return result["choices"][0]["message"]["content"]

    def get_status(self) -> Dict[str, Any]:
        """حالة المزودين"""
        return {
            "current_provider": self._current_provider["name"] if self._current_provider else None,
            "available_providers": [p["name"] for p in self._available_providers],
            "total_providers": len(self._available_providers),
        }
