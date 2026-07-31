"""
Datasource Module — وحدة مصادر البيانات
=========================================
يتكامل مع مزودي بيانات خارجيين عبر MCP (Model Context Protocol)
وأدوات LangChain الجاهزة.

يدعم: LinkedIn, Twitter/X, Zillow, Amazon, Yahoo Finance, Active Jobs
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


# ──────────────────────────────────────────────
# تعريف المزودين المتاحين
# ──────────────────────────────────────────────

@dataclass
class DatasourceProvider:
    """تمثيل مزود بيانات واحد"""
    name: str
    description: str
    endpoints: List[str] = field(default_factory=list)
    requires_auth: bool = True
    auth_env_var: Optional[str] = None
    enabled: bool = False


# قائمة المزودين المدعومين
AVAILABLE_PROVIDERS: Dict[str, DatasourceProvider] = {
    "linkedin": DatasourceProvider(
        name="linkedin",
        description="بيانات LinkedIn — ملفات شركات وأشخاص ومنشورات",
        endpoints=["profile", "company", "posts", "search"],
        auth_env_var="LINKEDIN_API_KEY",
    ),
    "twitter": DatasourceProvider(
        name="twitter",
        description="بيانات Twitter/X — تغريدات ومستخدمون وترندات",
        endpoints=["tweets", "user", "search", "trends"],
        auth_env_var="TWITTER_API_KEY",
    ),
    "zillow": DatasourceProvider(
        name="zillow",
        description="بيانات Zillow العقارية — أسعار وتقييمات",
        endpoints=["property", "search", "zestimate", "market"],
        auth_env_var="ZILLOW_API_KEY",
    ),
    "amazon": DatasourceProvider(
        name="amazon",
        description="بيانات Amazon — منتجات وأسعار ومراجعات",
        endpoints=["product", "search", "reviews", "pricing"],
        auth_env_var="AMAZON_API_KEY",
    ),
    "yahoo_finance": DatasourceProvider(
        name="yahoo_finance",
        description="بيانات Yahoo Finance — أسهم وبيانات مالية",
        endpoints=["quote", "historical", "news", "financials"],
        auth_env_var="YAHOO_FINANCE_API_KEY",
    ),
    "active_jobs": DatasourceProvider(
        name="active_jobs",
        description="بيانات الوظائف النشطة — قوائم وفرص عمل",
        endpoints=["jobs", "search", "company"],
        auth_env_var="ACTIVE_JOBS_API_KEY",
    ),
}


class DatasourceModule:
    """
    وحدة مصادر البيانات
    --------------------
    تدير الاتصال بمزودي البيانات الخارجيين وتوفر واجهة موحدة
    للاستعلام عن البيانات من أي مزود متاح.
    """

    def __init__(self, providers_config: Optional[Dict[str, Any]] = None):
        self.providers: Dict[str, DatasourceProvider] = {}
        self._load_providers(providers_config or {})

    def _load_providers(self, config: Dict[str, Any]) -> None:
        """تحميل المزودين المتاحين بناءً على الإعدادات ومتغيرات البيئة"""
        for name, provider in AVAILABLE_PROVIDERS.items():
            # التحقق من وجود مفتاح API في البيئة
            if provider.auth_env_var:
                api_key = os.getenv(provider.auth_env_var, "")
                provider.enabled = bool(api_key)

            # تجاوز بالإعدادات اليدوية
            if name in config:
                provider.enabled = config[name].get("enabled", provider.enabled)

            self.providers[name] = provider

    def list_available(self) -> List[Dict[str, Any]]:
        """إرجاع قائمة بجميع المزودين المتاحين وحالتهم"""
        result = []
        for name, provider in self.providers.items():
            result.append({
                "name": provider.name,
                "description": provider.description,
                "endpoints": provider.endpoints,
                "enabled": provider.enabled,
                "requires_auth": provider.requires_auth,
            })
        return result

    def get_endpoints(self, provider_name: str) -> List[str]:
        """الحصول على نقاط النهاية لمزود معين"""
        provider = self.providers.get(provider_name)
        if not provider:
            raise ValueError(f"المزود '{provider_name}' غير موجود")
        return provider.endpoints

    def execute_call(
        self,
        provider_name: str,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        تنفيذ استدعاء على مزود بيانات معين
        ------------------------------------
        محاكاة استدعاء API حقيقي — في الإنتاج يتم استبدالها
        بطلبات HTTP حقيقية أو أدوات MCP.
        """
        provider = self.providers.get(provider_name)
        if not provider:
            return {
                "success": False,
                "error": f"المزود '{provider_name}' غير موجود",
                "data": None,
            }

        if not provider.enabled:
            return {
                "success": False,
                "error": f"المزود '{provider_name}' غير مفعّل. "
                         f"تحقق من متغير البيئة {provider.auth_env_var}",
                "data": None,
            }

        if endpoint not in provider.endpoints:
            return {
                "success": False,
                "error": f"نقطة النهاية '{endpoint}' غير مدعومة. "
                         f"المدعومة: {provider.endpoints}",
                "data": None,
            }

        # في الإنتاج: استدعاء API حقيقي عبر MCP أو httpx
        # هنا نرجع استجابة وهمية للتوضيح
        return {
            "success": True,
            "provider": provider_name,
            "endpoint": endpoint,
            "params": params or {},
            "data": f"[بيانات من {provider_name}/{endpoint} — استبدل بطلب MCP حقيقي]",
        }

    def get_tool_descriptions(self) -> str:
        """إرجاع وصف نصي لجميع المزودين المتاحين (لاستخدامه في الـ prompt)"""
        lines = ["## مزودو البيانات المتاحون:\n"]
        for name, provider in self.providers.items():
            status = "✅ مفعّل" if provider.enabled else "❌ غير مفعّل"
            lines.append(
                f"- **{name}** ({status}): {provider.description}\n"
                f"  النقاط: {', '.join(provider.endpoints)}"
            )
        return "\n".join(lines)

    def to_json(self) -> str:
        """تصدير حالة الوحدة كـ JSON"""
        return json.dumps({
            "providers": self.list_available(),
        }, ensure_ascii=False, indent=2)
