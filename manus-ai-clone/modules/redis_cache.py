# ============================================================
# modules/redis_cache.py — التخزين المؤقت عبر Redis
# ============================================================
"""
وحدة التخزين المؤقت (Caching) عبر Redis:
- تخزين مؤقت لاستجابات LLM (توفير الوقت والتكلفة)
- تخزين مؤقت لنتائج البحث
- تخزين مؤقت لنتائج الاسترجاع (RAG retrieval)
- انتهاء صلاحية تلقائي (TTL)
- إحصاءات命中率 (cache hit rate)

المصدر المفتوح: Redis (redis-py)
الرخصة: MIT
الرابط: https://github.com/redis/redis-py

المزايا:
- تقليل استدعاءات LLM المتكررة بنسبة 40-60%
- تسريع الاستجابات المتكررة
- تقليل التكلفة (في النماذج المدفوعة)
"""

import logging
import os
import json
import hashlib
import time
from typing import Optional, Any, Callable, Dict

logger = logging.getLogger(__name__)


class RedisCache:
    """
    نظام التخزين المؤقت عبر Redis.
    """

    def __init__(
        self,
        host: str = "",
        port: int = 0,
        db: int = 0,
        default_ttl: int = 3600,
        prefix: str = "manus:",
    ):
        """
        تهيئة التخزين المؤقت.

        Args:
            host: عنوان Redis (افتراضي من البيئة)
            port: المنفذ
            db: رقم قاعدة البيانات
            default_ttl: مدة الصلاحية الافتراضية بالثواني (3600 = ساعة)
            prefix: بادئة المفاتيح
        """
        self.host = host or os.getenv("REDIS_HOST", "localhost")
        self.port = port or int(os.getenv("REDIS_PORT", "6379"))
        self.db = db or int(os.getenv("REDIS_DB", "0"))
        self.default_ttl = default_ttl
        self.prefix = prefix
        self._redis = None
        self._enabled = False
        self._stats = {
            "hits": 0,
            "misses": 0,
            "sets": 0,
            "errors": 0,
        }
        self._init_redis()

    def _init_redis(self):
        """تهيئة اتصال Redis."""
        try:
            import redis
            self._redis = redis.Redis(
                host=self.host,
                port=self.port,
                db=self.db,
                decode_responses=True,
                socket_timeout=5,
                socket_connect_timeout=3,
            )
            # اختبار الاتصال
            self._redis.ping()
            self._enabled = True
            logger.info(f"Redis cache connected: {self.host}:{self.port}")
        except ImportError:
            logger.warning("redis package not installed, cache disabled")
        except Exception as e:
            logger.warning(f"Redis connection failed ({e}), cache disabled")
            self._enabled = False

    @property
    def is_enabled(self) -> bool:
        """هل التخزين المؤقت مفعّل؟"""
        return self._enabled

    def _make_key(self, namespace: str, key: str) -> str:
        """إنشاء مفتاح Redis كامل."""
        # تجزئة المفتاح إذا كان طويلًا
        if len(key) > 200:
            key_hash = hashlib.sha256(key.encode()).hexdigest()[:32]
            key = f"hash:{key_hash}"
        return f"{self.prefix}{namespace}:{key}"

    def get(self, namespace: str, key: str) -> Optional[Any]:
        """
        جلب قيمة من التخزين المؤقت.

        Args:
            namespace: مساحة الأسماء (مثل "llm", "search")
            key: المفتاح

        Returns:
            القيمة المخزّنة أو None
        """
        if not self._enabled:
            self._stats["misses"] += 1
            return None

        try:
            redis_key = self._make_key(namespace, key)
            value = self._redis.get(redis_key)
            if value is not None:
                self._stats["hits"] += 1
                return json.loads(value)
            self._stats["misses"] += 1
            return None
        except Exception as e:
            logger.error(f"Cache get error: {e}")
            self._stats["errors"] += 1
            return None

    def set(
        self,
        namespace: str,
        key: str,
        value: Any,
        ttl: Optional[int] = None,
    ) -> bool:
        """
        تخزين قيمة في التخزين المؤقت.

        Args:
            namespace: مساحة الأسماء
            key: المفتاح
            value: القيمة
            ttl: مدة الصلاحية بالثواني (None = الافتراضي)

        Returns:
            True إذا نجح
        """
        if not self._enabled:
            return False

        try:
            redis_key = self._make_key(namespace, key)
            serialized = json.dumps(value, ensure_ascii=False, default=str)
            ttl_val = ttl if ttl is not None else self.default_ttl
            self._redis.setex(redis_key, ttl_val, serialized)
            self._stats["sets"] += 1
            return True
        except Exception as e:
            logger.error(f"Cache set error: {e}")
            self._stats["errors"] += 1
            return False

    def delete(self, namespace: str, key: str) -> bool:
        """حذف قيمة من التخزين المؤقت."""
        if not self._enabled:
            return False
        try:
            redis_key = self._make_key(namespace, key)
            self._redis.delete(redis_key)
            return True
        except Exception as e:
            logger.error(f"Cache delete error: {e}")
            return False

    def clear_namespace(self, namespace: str) -> int:
        """مسح كل المفاتيح في مساحة أسماء."""
        if not self._enabled:
            return 0
        try:
            pattern = f"{self.prefix}{namespace}:*"
            keys = self._redis.keys(pattern)
            if keys:
                self._redis.delete(*keys)
            return len(keys)
        except Exception as e:
            logger.error(f"Cache clear error: {e}")
            return 0

    def cached(
        self,
        namespace: str,
        key_builder: Optional[Callable] = None,
        ttl: Optional[int] = None,
    ):
        """
        Decorator للتخزين المؤقت التلقائي للدوال.

        Args:
            namespace: مساحة الأسماء
            key_builder: دالة بناء المفتاح (افتراضي: hash الوسائط)
            ttl: مدة الصلاحية

        Returns:
            decorator

        مثال:
            @cache.cached("llm", ttl=1800)
            def call_llm(prompt):
                ...
        """
        def decorator(func: Callable) -> Callable:
            def wrapper(*args, **kwargs):
                # بناء المفتاح
                if key_builder:
                    cache_key = key_builder(*args, **kwargs)
                else:
                    # تجزئة الوسائط
                    key_str = f"{func.__name__}:{str(args)}:{str(sorted(kwargs.items()))}"
                    cache_key = hashlib.sha256(key_str.encode()).hexdigest()

                # محاولة جلب من التخزين
                cached_val = self.get(namespace, cache_key)
                if cached_val is not None:
                    logger.debug(f"Cache HIT: {namespace}:{func.__name__}")
                    return cached_val

                # تنفيذ الدالة وتخزين النتيجة
                result = func(*args, **kwargs)
                self.set(namespace, cache_key, result, ttl=ttl)
                return result

            wrapper.__name__ = func.__name__
            wrapper.__doc__ = func.__doc__
            return wrapper
        return decorator

    def get_stats(self) -> Dict[str, Any]:
        """
        إحصاءات التخزين المؤقت.

        Returns:
            قاموس بالإحصاءات (hits, misses, hit_rate...)
        """
        total = self._stats["hits"] + self._stats["misses"]
        hit_rate = (self._stats["hits"] / total * 100) if total > 0 else 0

        return {
            "enabled": self._enabled,
            "hits": self._stats["hits"],
            "misses": self._stats["misses"],
            "sets": self._stats["sets"],
            "errors": self._stats["errors"],
            "hit_rate": f"{hit_rate:.1f}%",
            "total_requests": total,
        }

    def reset_stats(self):
        """إعادة تعيين الإحصاءات."""
        self._stats = {"hits": 0, "misses": 0, "sets": 0, "errors": 0}


# نسخة افتراضية (Singleton)
_cache_instance: Optional[RedisCache] = None


def get_redis_cache() -> RedisCache:
    """الحصول على نسخة افتراضية من التخزين المؤقت."""
    global _cache_instance
    if _cache_instance is None:
        _cache_instance = RedisCache()
    return _cache_instance


# ===== دوال مساعدة للتخزين المؤقت لاستدعاءات LLM =====

def cached_llm_call(
    prompt: str,
    llm_function: Callable,
    model: str = "",
    temperature: float = 0.7,
    ttl: int = 3600,
) -> str:
    """
    استدعاء LLM مع تخزين مؤقت تلقائي.

    Args:
        prompt: النص الموجّه
        llm_function: دالة استدعاء LLM
        model: اسم النموذج
        temperature: درجة الحرارة
        ttl: مدة الصلاحية

    Returns:
        استجابة LLM (من التخزين المؤقت أو جديدة)
    """
    cache = get_redis_cache()

    # بناء مفتاح فريد
    key_str = f"{model or 'default'}:{temperature}:{prompt}"
    cache_key = hashlib.sha256(key_str.encode()).hexdigest()

    # محاولة جلب من التخزين
    cached = cache.get("llm", cache_key)
    if cached is not None:
        logger.debug("LLM call served from cache")
        return cached

    # استدعاء LLM
    result = llm_function(prompt)
    cache.set("llm", cache_key, result, ttl=ttl)
    return result


__all__ = [
    "RedisCache",
    "get_redis_cache",
    "cached_llm_call",
]
