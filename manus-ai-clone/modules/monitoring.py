# ============================================================
# modules/monitoring.py — مراقبة وتتبع الأداء (Langfuse)
# ============================================================
"""
نظام المراقبة والتتبع:
- Langfuse Integration: تتبع traces و spans
- Performance Metrics: قياس الأداء
- Error Tracking: تتبع الأخطاء
"""

from __future__ import annotations
import logging
import os
import time
from typing import Dict, Any, Optional, Callable
from functools import wraps
from contextlib import contextmanager

logger = logging.getLogger(__name__)


class Monitor:
    """
    نظام مراقبة شامل:
    - Langfuse للتتبع
    - Metrics محلية
    - Error tracking
    """

    def __init__(self):
        self.langfuse_client = None
        self._metrics: Dict[str, Any] = {
            "total_tasks": 0,
            "successful_tasks": 0,
            "failed_tasks": 0,
            "total_duration": 0.0,
            "tools_used": {},
            "agents_used": {},
        }
        self._init_langfuse()

    def _init_langfuse(self):
        """تهيئة Langfuse"""
        try:
            from langfuse import Langfuse

            self.langfuse_client = Langfuse(
                public_key=os.getenv("LANGFUSE_PUBLIC_KEY", ""),
                secret_key=os.getenv("LANGFUSE_SECRET_KEY", ""),
                host=os.getenv("LANGFUSE_HOST", "https://cloud.langfuse.com"),
            )
            logger.info("✅ تم تهيئة Langfuse")
        except ImportError:
            logger.info("Langfuse غير مثبت — يتم استخدام المراقبة المحلية فقط")
        except Exception as e:
            logger.warning(f"فشل تهيئة Langfuse: {e}")

    @contextmanager
    def trace_task(self, name: str, user_id: str = "default"):
        """
        تتبع مهمة كاملة (context manager).

        Usage:
            with monitor.trace_task("research_task") as trace:
                # تنفيذ المهمة
        """
        start_time = time.time()
        self._metrics["total_tasks"] += 1

        langfuse_trace = None
        if self.langfuse_client:
            try:
                langfuse_trace = self.langfuse_client.trace(
                    name=name,
                    user_id=user_id,
                    tags=["manus-ai-clone"],
                )
            except Exception as e:
                logger.debug(f"Langfuse trace error: {e}")

        trace_data = {
            "name": name,
            "start_time": start_time,
            "status": "running",
            "trace": langfuse_trace,
        }

        yield trace_data

        # تحديث المقاييس
        duration = time.time() - start_time
        self._metrics["total_duration"] += duration
        trace_data["duration"] = duration

        # تسجيل في Langfuse
        if langfuse_trace:
            try:
                langfuse_trace.update(
                    output=trace_data.get("result", ""),
                    metadata={"duration": duration, "status": trace_data.get("status", "completed")},
                )
            except Exception:
                pass

    def record_success(self, agent_name: str = "", tool_name: str = ""):
        """تسجيل نجاح"""
        self._metrics["successful_tasks"] += 1
        if agent_name:
            self._metrics["agents_used"][agent_name] = self._metrics["agents_used"].get(agent_name, 0) + 1
        if tool_name:
            self._metrics["tools_used"][tool_name] = self._metrics["tools_used"].get(tool_name, 0) + 1

    def record_failure(self, agent_name: str = "", error: str = ""):
        """تسجيل فشل"""
        self._metrics["failed_tasks"] += 1
        logger.error(f"فشل: {agent_name} — {error}")

    def record_tool_usage(self, tool_name: str):
        """تسجيل استخدام أداة"""
        self._metrics["tools_used"][tool_name] = self._metrics["tools_used"].get(tool_name, 0) + 1

    def record_agent_usage(self, agent_name: str):
        """تسجيل استخدام وكيل"""
        self._metrics["agents_used"][agent_name] = self._metrics["agents_used"].get(agent_name, 0) + 1

    def get_metrics(self) -> Dict[str, Any]:
        """الحصول على المقاييس"""
        avg_duration = (
            self._metrics["total_duration"] / self._metrics["total_tasks"]
            if self._metrics["total_tasks"] > 0
            else 0
        )

        return {
            **self._metrics,
            "average_duration": round(avg_duration, 2),
            "success_rate": (
                round(self._metrics["successful_tasks"] / self._metrics["total_tasks"] * 100, 1)
                if self._metrics["total_tasks"] > 0
                else 0
            ),
        }

    def generate_span(self, name: str, input_data: Any = None, output_data: Any = None):
        """إنشاء span في Langfuse"""
        if self.langfuse_client:
            try:
                return self.langfuse_client.span(
                    name=name,
                    input=input_data,
                    output=output_data,
                )
            except Exception:
                return None
        return None


# Singleton
monitor = Monitor()


def tracked_tool(func: Callable) -> Callable:
    """Decorator لتتبع استخدام الأدوات"""
    @wraps(func)
    def wrapper(*args, **kwargs):
        monitor.record_tool_usage(func.__name__)
        return func(*args, **kwargs)
    return wrapper


def tracked_agent(func: Callable) -> Callable:
    """Decorator لتتبع استخدام الوكلاء"""
    @wraps(func)
    def wrapper(*args, **kwargs):
        agent_name = args[0].name if args and hasattr(args[0], 'name') else func.__name__
        monitor.record_agent_usage(agent_name)
        start = time.time()
        try:
            result = func(*args, **kwargs)
            monitor.record_success(agent_name)
            return result
        except Exception as e:
            monitor.record_failure(agent_name, str(e))
            raise
        finally:
            duration = time.time() - start
            logger.debug(f"{agent_name} duration: {duration:.2f}s")
    return wrapper
