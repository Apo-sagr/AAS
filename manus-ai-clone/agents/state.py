"""
Agent State — حالة الوكيل المشتركة
====================================
يحدد بنية الحالة التي تتدفق بين الوكلاء في LangGraph.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class AgentState:
    """
    الحالة المشتركة بين الوكلاء
    ----------------------------
    تتدفق عبر StateGraph في LangGraph:
    Planner → Executor → Verifier → (loop أو complete)
    """
    # المهمة الأساسية
    goal: str = ""

    # الخطة من Planner
    plan: List[Dict[str, Any]] = field(default_factory=list)
    current_step_index: int = 0

    # سجل التنفيذ من Executor
    execution_log: List[Dict[str, Any]] = field(default_factory=list)

    # نتائج التحقق من Verifier
    verification_results: List[Dict[str, Any]] = field(default_factory=list)

    # الرسائل (للمحادثة مع المستخدم)
    messages: List[Dict[str, str]] = field(default_factory=list)

    # الحالة النهائية
    is_complete: bool = False
    final_answer: str = ""

    # أدوات مساعدة
    todo_content: str = ""
    errors: List[str] = field(default_factory=list)
    max_iterations: int = 20
    current_iteration: int = 0

    # بيانات إضافية
    context: Dict[str, Any] = field(default_factory=dict)
    files_created: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "goal": self.goal,
            "plan": self.plan,
            "current_step_index": self.current_step_index,
            "execution_log": self.execution_log,
            "verification_results": self.verification_results,
            "messages": self.messages,
            "is_complete": self.is_complete,
            "final_answer": self.final_answer,
            "todo_content": self.todo_content,
            "errors": self.errors,
            "max_iterations": self.max_iterations,
            "current_iteration": self.current_iteration,
            "context": self.context,
            "files_created": self.files_created,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AgentState":
        return cls(
            goal=data.get("goal", ""),
            plan=data.get("plan", []),
            current_step_index=data.get("current_step_index", 0),
            execution_log=data.get("execution_log", []),
            verification_results=data.get("verification_results", []),
            messages=data.get("messages", []),
            is_complete=data.get("is_complete", False),
            final_answer=data.get("final_answer", ""),
            todo_content=data.get("todo_content", ""),
            errors=data.get("errors", []),
            max_iterations=data.get("max_iterations", 20),
            current_iteration=data.get("current_iteration", 0),
            context=data.get("context", {}),
            files_created=data.get("files_created", []),
        )

    def add_message(self, role: str, content: str) -> None:
        """إضافة رسالة للسجل"""
        self.messages.append({"role": role, "content": content})

    def add_execution_log(self, step: str, tool: str, result: str, success: bool = True) -> None:
        """إضافة سجل تنفيذ"""
        self.execution_log.append({
            "step": step,
            "tool": tool,
            "result": result,
            "success": success,
        })

    def add_error(self, error: str) -> None:
        """إضافة خطأ"""
        self.errors.append(error)

    @property
    def current_step(self) -> Optional[Dict[str, Any]]:
        """الخطوة الحالية في الخطة"""
        if 0 <= self.current_step_index < len(self.plan):
            return self.plan[self.current_step_index]
        return None

    @property
    def progress_percentage(self) -> float:
        """نسبة التقدم"""
        if not self.plan:
            return 0.0
        completed = sum(1 for step in self.plan if step.get("status") == "completed")
        return round(completed / len(self.plan) * 100, 1)
