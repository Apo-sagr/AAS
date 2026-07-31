"""
Agents Package — الوكلاء
=========================
يجمع جميع الوكلاء ونظام التنسيق:
- PlannerAgent: وكيل التخطيط
- ExecutionAgent: وكيل التنفيذ
- VerificationAgent: وكيل التحقق
- MultiAgentCoordinator: منسق LangGraph
- AgentState: الحالة المشتركة
- CodeActEngine: محرك تنفيذ الكود الديناميكي

الوكلاء الأمنيون المتخصصون:
- SecurityPentestAgent: وكيل اختبار الاختراق
- SecurityAuditAgent: وكيل تدقيق الكود (SAST)
- SecurityReversingAgent: وكيل الهندسة العكسية
- MobileSecurityAgent: وكيل فحص تطبيقات الهاتف
- SecurityAgentRouter: موجه الوكلاء الأمنيين
"""

from .state import AgentState
from .base_agent import BaseAgent
from .planner_agent import PlannerAgent, PLANNER_SYSTEM_PROMPT
from .execution_agent import ExecutionAgent, EXECUTOR_SYSTEM_PROMPT
from .verification_agent import VerificationAgent, VERIFIER_SYSTEM_PROMPT
from .coordinator import MultiAgentCoordinator

# === وكلاء جدد (مرحلة التطوير) ===
from .deep_research_agent import DeepResearchAgent
from .code_agent import CodeAgent
from .data_analysis_agent import DataAnalysisAgent
from .memory_agent import MemoryAgent

# الوكلاء الأمنيون
from .security_agents import (
    SecurityPentestAgent,
    SecurityAuditAgent,
    SecurityReversingAgent,
    MobileSecurityAgent,
    SecurityAgentRouter,
)

__all__ = [
    "AgentState",
    "BaseAgent",
    "PlannerAgent",
    "PLANNER_SYSTEM_PROMPT",
    "ExecutionAgent",
    "EXECUTOR_SYSTEM_PROMPT",
    "VerificationAgent",
    "VERIFIER_SYSTEM_PROMPT",
    "MultiAgentCoordinator",
    # الوكلاء الأمنيون
    "SecurityPentestAgent",
    "SecurityAuditAgent",
    "SecurityReversingAgent",
    "MobileSecurityAgent",
    "SecurityAgentRouter",
    # وكلاء جدد
    "DeepResearchAgent",
    "CodeAgent",
    "DataAnalysisAgent",
    "MemoryAgent",
]
