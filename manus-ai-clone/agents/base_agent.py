"""
Base Agent — الوكيل الأساسي
=============================
الفئة الأساسية لجميع الوكلاء (Planner, Executor, Verifier).
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from .state import AgentState

logger = logging.getLogger(__name__)


class BaseAgent:
    """
    الوكيل الأساسي
    ---------------
    يوفر الوظائف المشتركة لجميع الوكلاء:
    - الوصول إلى LLM
    - إدارة الأدوات
    - التسجيل
    """

    def __init__(
        self,
        name: str,
        llm: Optional[Any] = None,
        tools: Optional[List[Any]] = None,
        system_prompt: str = "",
    ):
        self.name = name
        self.llm = llm
        self.tools = tools or []
        self.system_prompt = system_prompt
        self.logger = logging.getLogger(f"agent.{name}")

    # ------------------------------------------------------------------ #
    #  LM Studio (الافتراضي — اكتشاف تلقائي على المنفذ 1234)
    # ------------------------------------------------------------------ #
    def _discover_lm_studio(self) -> "dict | None":
        """
        اكتشاف LM Studio تلقائياً.

        يتحقق من:
        1. LMSTUDIO_BASE_URL (افتراضي: http://localhost:1234/v1)
        2. طلب /v1/models للحصول على قائمة النماذج المحملة

        Returns:
            dict: {base_url, model, api_key} إذا تم اكتشاف LM Studio
            None: إذا لم يكن LM Studio متاحاً
        """
        import os
        try:
            import httpx
            _use_requests = False
        except ImportError:
            try:
                import requests
                _use_requests = True
            except ImportError:
                self.logger.warning("لا يوجد httpx أو requests للاكتشاف")
                return None

        base_url = os.getenv("LMSTUDIO_BASE_URL", "http://localhost:1234/v1")
        api_key = os.getenv("LMSTUDIO_API_KEY", "lm-studio")
        timeout = float(os.getenv("LMSTUDIO_TIMEOUT", "30"))

        models_url = base_url.rstrip("/") + "/models"
        try:
            if _use_requests:
                resp = requests.get(models_url, timeout=timeout,
                                     headers={"Authorization": f"Bearer {api_key}"})
            else:
                with httpx.Client(timeout=timeout) as client:
                    resp = client.get(models_url,
                                      headers={"Authorization": f"Bearer {api_key}"})

            status = getattr(resp, "status_code", 200)
            if status != 200:
                self.logger.debug(f"[LM Studio] {models_url} رد بّ {status}")
                return None

            data = resp.json() if hasattr(resp, "json") else {}
            models = data.get("data", [])

            if not models:
                self.logger.debug("[LM Studio] لا توجد نماذج محملة")
                return None

            model_id = models[0].get("id", "")
            preferred = os.getenv("LMSTUDIO_MODEL", "")
            if preferred:
                for m in models:
                    if preferred in m.get("id", ""):
                        model_id = m["id"]
                        break

            self.logger.info(
                f"[LM Studio] ✅ تم اكتشاف LM Studio: model={model_id}, url={base_url}"
            )
            return {"base_url": base_url, "model": model_id, "api_key": api_key}

        except Exception as exc:
            self.logger.debug(f"[LM Studio] غير متاح ({exc})")
            return None

    def _get_lmstudio_llm(self) -> Any:
        """
        إنشاء LLM عبر LM Studio.

        LM Studio خادم محلي OpenAI-compatible يعمل على المنفذ 1234.
        يتم اكتشاف النموذج تلقائياً عبر /v1/models.

        المتغيرات البيئية:
          LMSTUDIO_BASE_URL  — عنوان الخادم (افتراضي: http://localhost:1234/v1)
          LMSTUDIO_API_KEY   — مفتاح API (افتراضي: lm-studio)
          LMSTUDIO_MODEL     — اسم النموذج (افتراضي: اكتشاف تلقائي)
        """
        import os
        from langchain_openai import ChatOpenAI

        info = self._discover_lm_studio()
        if info is None:
            raise RuntimeError("LM Studio غير متاح على http://localhost:1234/v1")

        base_url = info["base_url"]
        model = info["model"]
        api_key = info["api_key"]
        temperature = float(os.getenv("LLM_TEMPERATURE", "0.0"))
        max_tokens = int(os.getenv("LLM_MAX_TOKENS", "4096"))

        self.logger.info(
            f"[LM Studio] الاتصال: model={model}, base_url={base_url}"
        )

        return ChatOpenAI(
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            api_key=api_key,
            base_url=base_url,
        )

    # ------------------------------------------------------------------ #
    #  دعم النماذج المحلية (Local Models)
    # ------------------------------------------------------------------ #
    def _get_local_llm(self) -> Any:
        """
        إنشاء LLM محلي عبر خادم متوافق مع OpenAI API.

        يدعم هذا المسار جميع الخوادم التالية:
          • Ollama            → http://localhost:11434/v1
          • vLLM             → http://localhost:8000/v1
          • LM Studio        → http://localhost:1234/v1
          • llama.cpp server → http://localhost:8080/v1
          • TGI (HuggingFace)→ http://localhost:8080/v1
          • أي خادم OpenAI-compatible

        المتغيرات البيئية المطلوبة:
          LOCAL_LLM_BASE_URL  — عنوان الخادم (يجب أن ينتهي بـ /v1)
          LOCAL_LLM_MODEL     — اسم النموذج (مثل llama3, qwen2.5:14b, ...)

        متغيرات اختيارية:
          LOCAL_LLM_API_KEY   — مفتاح API (إن كان الخادم يتطلبه، افتراضي: "not-needed")
          LLM_TEMPERATURE      — درجة الحرارة (افتراضي: 0.0)
          LLM_MAX_TOKENS       — الحد الأقصى للتوكنز (افتراضي: 4096)
        """
        import os
        from langchain_openai import ChatOpenAI

        base_url = os.getenv("LOCAL_LLM_BASE_URL", "http://localhost:11434/v1")
        model = os.getenv("LOCAL_LLM_MODEL", "llama3")
        api_key = os.getenv("LOCAL_LLM_API_KEY", "not-needed")
        temperature = float(os.getenv("LLM_TEMPERATURE", "0.0"))
        max_tokens = int(os.getenv("LLM_MAX_TOKENS", "4096"))

        self.logger.info(
            f"[Local LLM] الاتصال بالخادم المحلي: model={model}, base_url={base_url}"
        )

        return ChatOpenAI(
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            api_key=api_key,
            base_url=base_url,
        )

    def _get_ollama_llm(self) -> Any:
        """
        إنشاء LLM عبر Ollama مباشرة (بدلًا من OpenAI-compatible API).

        المتغيرات البيئية:
          OLLAMA_BASE_URL — عنوان خادم Ollama (افتراضي: http://localhost:11434)
          OLLAMA_MODEL    — اسم النموذج (افتراضي: llama3)
        """
        import os
        from langchain_community.chat_models import ChatOllama

        base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        model = os.getenv("OLLAMA_MODEL", os.getenv("LOCAL_LLM_MODEL", "llama3"))
        temperature = float(os.getenv("LLM_TEMPERATURE", "0.0"))

        self.logger.info(
            f"[Ollama] الاتصال بـ Ollama: model={model}, base_url={base_url}"
        )

        return ChatOllama(
            model=model,
            temperature=temperature,
            base_url=base_url,
        )

    def _get_llm(self) -> Any:
        """
        الحصول على LLM — ينشئه إن لم تكن موجودًا.

        الافتراضي: LM Studio (اكتشاف تلقائي على المنفذ 1234).

        ترتيب الأولوية (تُحدَّد عبر متغير البيئة LLM_PROVIDER):
          1. "lmstudio"  → LM Studio (خادم محلي OpenAI-compatible، المنفذ 1234)
          2. "local"    → خادم محلي متوافق مع OpenAI (Ollama / vLLM / llama.cpp)
          3. "ollama"   → Ollama مباشرة عبر ChatOllama
          4. "openai"   → OpenAI API (تتطلب OPENAI_API_KEY)
          5. "anthropic"→ Anthropic Claude API (تتطلب ANTHROPIC_API_KEY)

        التبديل التلقائي (AUTO_FALLBACK):
          إذا فشل المزود المحدد، يجرّب النظام المزودات التالية تلقائياً:
          LM Studio → Ollama → OpenAI → Anthropic → local

        إذا لم يُحدد LLM_PROVIDER، الافتراضي هو "lmstudio".
        """
        if self.llm is not None:
            return self.llm

        import os

        provider = os.getenv("LLM_PROVIDER", "lmstudio").lower().strip()
        auto_fallback = os.getenv("LLM_AUTO_FALLBACK", "true").lower() == "true"

        # قائمة المحاولات بالترتيب
        all_providers = ["lmstudio", "ollama", "openai", "anthropic", "local"]
        if provider and provider in all_providers:
            ordered = [provider] + [p for p in all_providers if p != provider]
        else:
            ordered = all_providers

        if not auto_fallback:
            ordered = [provider] if provider else ["lmstudio"]

        errors = []

        for prov in ordered:
            try:
                if prov == "lmstudio":
                    self.llm = self._get_lmstudio_llm()
                    self.logger.info(f"✅ تم الاتصال بّ LM Studio")
                    return self.llm

                elif prov == "local":
                    self.llm = self._get_local_llm()
                    self.logger.info(f"✅ تم الاتصال بالخادم المحلي")
                    return self.llm

                elif prov == "ollama":
                    self.llm = self._get_ollama_llm()
                    self.logger.info(f"✅ تم الاتصال بّ Ollama")
                    return self.llm

                elif prov == "openai":
                    api_key = os.getenv("OPENAI_API_KEY")
                    if not api_key:
                        errors.append("OpenAI: لا يوجد OPENAI_API_KEY")
                        continue
                    from langchain_openai import ChatOpenAI
                    self.llm = ChatOpenAI(
                        model=os.getenv("LLM_MODEL", "gpt-4o"),
                        temperature=0,
                        api_key=api_key,
                    )
                    self.logger.info(f"✅ تم الاتصال بّ OpenAI")
                    return self.llm

                elif prov == "anthropic":
                    api_key = os.getenv("ANTHROPIC_API_KEY")
                    if not api_key:
                        errors.append("Anthropic: لا يوجد ANTHROPIC_API_KEY")
                        continue
                    from langchain_anthropic import ChatAnthropic
                    self.llm = ChatAnthropic(
                        model=os.getenv("ANTHROPIC_MODEL", "claude-3-5-sonnet-20241022"),
                        temperature=0,
                        api_key=api_key,
                    )
                    self.logger.info(f"✅ تم الاتصال بّ Anthropic")
                    return self.llm

            except Exception as exc:
                errors.append(f"{prov}: {exc}")
                self.logger.warning(f"فشل {prov}: {exc}")
                continue

        raise RuntimeError(
            "لا يوجد LLM متاح بعد تجربة جميع المزودات.\n"
            "الأخطاء:\n" +
            "\n".join(f"  - {e}" for e in errors) +
            "\n\nالخيارات:\n"
            "  1. شغّل LM Studio على المنفذ 1234 (الافتراضي)\n"
            "  2. حدد OPENAI_API_KEY لاستخدام OpenAI\n"
            "  3. حدد LLM_PROVIDER=ollama + OLLAMA_MODEL لاستخدام Ollama\n"
            "  4. حدد ANTHROPIC_API_KEY لاستخدام Claude"
        )

    def _call_llm(self, messages: List[Dict[str, str]]) -> str:
        """استدعاء LLM مع قائمة رسائل"""
        llm = self._get_llm()
        from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
        lc_messages = []
        for msg in messages:
            if msg["role"] == "system":
                lc_messages.append(SystemMessage(content=msg["content"]))
            elif msg["role"] == "user":
                lc_messages.append(HumanMessage(content=msg["content"]))
            elif msg["role"] == "assistant":
                lc_messages.append(AIMessage(content=msg["content"]))
        response = llm.invoke(lc_messages)
        return response.content if hasattr(response, "content") else str(response)

    def run(self, state: AgentState) -> AgentState:
        """نقطة الدخول الرئيسية — كل وكيل يطبقها"""
        raise NotImplementedError(f"الوكيل {self.name} لم يطبق run()")

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__}(name={self.name}, tools={len(self.tools)})>"
