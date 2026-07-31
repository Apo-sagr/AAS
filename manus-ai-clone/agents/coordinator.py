"""
Multi-Agent Coordinator — منسق الوكلاء عبر LangGraph
=====================================================
يربط الوكلاء الأربعة (Planner, Executor, Verifier, SecurityRouter) في StateGraph
يدور في حلقة حتى اكتمال المهمة.

التدفق: Planner → (Security Check) → Executor → Verifier → (loop أو complete)

يدعم أيضاً المهام الأمنية المتخصصة عبر SecurityAgentRouter:
- SecurityPentestAgent: اختبار الاختراق
- SecurityAuditAgent: تدقيق الكود (SAST)
- SecurityReversingAgent: الهندسة العكسية
- MobileSecurityAgent: فحص تطبيقات الهاتف
- MobileSecurityAgent (Pipeline): Pipeline كامل لفحص تطبيقات Android و APIs (4 مراحل)
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from .state import AgentState
from .base_agent import BaseAgent
from .planner_agent import PlannerAgent
from .execution_agent import ExecutionAgent
from .verification_agent import VerificationAgent
from .security_agents import (
    SecurityAgentRouter,
    SecurityPentestAgent,
    SecurityAuditAgent,
    SecurityReversingAgent,
    MobileSecurityAgent,
)

logger = logging.getLogger(__name__)

# كلمات مفتاحية لاكتشاف المهام الأمنية
SECURITY_KEYWORDS = [
    "security", "pentest", "penetration", "vulnerability", "exploit",
    "scan", "audit", "sast", "reverse engineer", "decompile", "disassemble",
    "binary", "malware", "mobile", "android", "apk", "ios", "ipa",
    "nmap", "nikto", "sqlmap", "gobuster", "nuclei", "mobsf",
    "ghidra", "ida pro", "frida", "cve", "cwe", "owasp",
    "اختراق", "ثغرة", "أمن", "امن", "تدقيق", "هندسة عكسية", "فحص",
    "تطبيق", "هاتف", "ثنائي", "برمجيات خبيثة",
]


def is_security_task(goal: str) -> bool:
    """تحديد ما إذا كانت المهمة أمنية بناءً على الكلمات المفتاحية."""
    goal_lower = goal.lower()
    return any(kw in goal_lower for kw in SECURITY_KEYWORDS)


class MultiAgentCoordinator:
    """
    منسق الوكلاء متعددي الوكلاء
    ----------------------------
    
    ينسق تدفق المعلومات بين الوكلاء:
    - Planner: يخطط
    - Executor: ينفذ
    - Verifier: يتحقق ويقرر المتابعة
    - SecurityAgentRouter: يوجه المهام الأمنية للوكيل المتخصص
    
    عند اكتشاف مهمة أمنية، يتم توجيهها إلى الوكيل الأمني المناسب
    بدلاً من تدفق Planner → Executor → Verifier العادي.
    """

    def __init__(
        self,
        planner: Optional[PlannerAgent] = None,
        executor: Optional[ExecutionAgent] = None,
        verifier: Optional[VerificationAgent] = None,
        security_router: Optional[SecurityAgentRouter] = None,
        use_langgraph: bool = True,
        security_agents_enabled: bool = True,
    ):
        self.planner = planner or PlannerAgent()
        self.executor = executor or ExecutionAgent()
        self.verifier = verifier or VerificationAgent()
        self.security_router = security_router or SecurityAgentRouter()
        self.use_langgraph = use_langgraph
        self.security_agents_enabled = security_agents_enabled
        self.graph = None
        self.security_graph = None
        self.logger = logging.getLogger("coordinator")

        if use_langgraph:
            self._build_graph()
            if self.security_agents_enabled:
                self._build_security_graph()

    def _build_graph(self):
        """بناء LangGraph StateGraph للتدفق العام"""
        try:
            from langgraph.graph import StateGraph, END
            from typing import TypedDict

            # تعريف حالة LangGraph
            class GraphState(TypedDict, total=False):
                goal: str
                plan: List[Dict[str, Any]]
                current_step_index: int
                execution_log: List[Dict[str, Any]]
                verification_results: List[Dict[str, Any]]
                messages: List[Dict[str, str]]
                is_complete: bool
                final_answer: str
                todo_content: str
                errors: List[str]
                max_iterations: int
                current_iteration: int
                context: Dict[str, Any]
                files_created: List[str]
                is_security_task: bool
                security_result: Dict[str, Any]

            # دوال العقد
            def route_node(state: GraphState) -> GraphState:
                """عقدة التوجيه: تحدد ما إذا كانت المهمة أمنية أم عامة."""
                goal = state.get("goal", "")
                if self.security_agents_enabled and is_security_task(goal):
                    state["is_security_task"] = True
                    self.logger.info(" routed to security agent")
                else:
                    state["is_security_task"] = False
                return state

            def plan_node(state: GraphState) -> GraphState:
                agent_state = AgentState.from_dict(state)
                result = self.planner.run(agent_state)
                return result.to_dict()

            def execute_node(state: GraphState) -> GraphState:
                agent_state = AgentState.from_dict(state)
                result = self.executor.run(agent_state)
                return result.to_dict()

            def verify_node(state: GraphState) -> GraphState:
                agent_state = AgentState.from_dict(state)
                result = self.verifier.run(agent_state)
                return result.to_dict()

            def security_node(state: GraphState) -> GraphState:
                """عقدة الوكيل الأمني: توجيه المهمة الأمنية للوكيل المتخصص."""
                goal = state.get("goal", "")
                agent_state = AgentState.from_dict(state)
                result = self.security_router.run(goal, agent_state)
                state["security_result"] = result
                state["is_complete"] = True
                state["final_answer"] = result.get("result", {}).get("final_answer", "")
                if not state["final_answer"]:
                    state["final_answer"] = (
                        f"اكتملت المهمة الأمنية عبر {result.get('agent_name', 'security agent')}. "
                        f"النوع: {result.get('agent_type', 'unknown')}"
                    )
                return state

            def should_continue(state: GraphState) -> str:
                if state.get("is_complete", False):
                    return END
                if state.get("current_step_index", 0) >= len(state.get("plan", [])):
                    return END
                if state.get("current_iteration", 0) >= state.get("max_iterations", 20):
                    return END
                return "execute"

            def route_after_check(state: GraphState) -> str:
                """التوجيه بعد فحص الأمان: أمني → security_node، عام → planner."""
                if state.get("is_security_task", False):
                    return "security"
                return "planner"

            # بناء الرسم
            workflow = StateGraph(GraphState)

            # العقد
            workflow.add_node("router", route_node)
            workflow.add_node("planner", plan_node)
            workflow.add_node("executor", execute_node)
            workflow.add_node("verifier", verify_node)
            workflow.add_node("security", security_node)

            # الحواف
            workflow.set_entry_point("router")
            workflow.add_conditional_edges("router", route_after_check, {
                "planner": "planner",
                "security": "security",
            })
            workflow.add_edge("planner", "executor")
            workflow.add_edge("executor", "verifier")
            workflow.add_conditional_edges("verifier", should_continue)
            workflow.add_edge("security", END)

            self.graph = workflow.compile()
            self.logger.info("LangGraph StateGraph built successfully (with security routing)")

        except ImportError:
            self.logger.warning("LangGraph غير متاح — استخدام وضع التشغيل اليدوي")
            self.use_langgraph = False
        except Exception as e:
            self.logger.error(f"فشل بناء LangGraph: {e}")
            self.use_langgraph = False

    def _build_security_graph(self):
        """بناء رسم بياني فرعي للوكلاء الأمنيين المتخصصين."""
        try:
            from langgraph.graph import StateGraph, END
            from typing import TypedDict

            class SecurityGraphState(TypedDict, total=False):
                goal: str
                agent_type: str
                execution_log: List[Dict[str, Any]]
                is_complete: bool
                final_answer: str
                context: Dict[str, Any]

            def pentest_node(state: SecurityGraphState) -> SecurityGraphState:
                agent = SecurityPentestAgent()
                agent_state = AgentState(goal=state.get("goal", ""))
                result = agent.run(agent_state)
                state["execution_log"] = result.execution_log
                state["final_answer"] = result.final_answer
                state["is_complete"] = True
                return state

            def audit_node(state: SecurityGraphState) -> SecurityGraphState:
                agent = SecurityAuditAgent()
                agent_state = AgentState(goal=state.get("goal", ""))
                result = agent.run(agent_state)
                state["execution_log"] = result.execution_log
                state["final_answer"] = result.final_answer
                state["is_complete"] = True
                return state

            def reversing_node(state: SecurityGraphState) -> SecurityGraphState:
                agent = SecurityReversingAgent()
                agent_state = AgentState(goal=state.get("goal", ""))
                result = agent.run(agent_state)
                state["execution_log"] = result.execution_log
                state["final_answer"] = result.final_answer
                state["is_complete"] = True
                return state

            def mobile_node(state: SecurityGraphState) -> SecurityGraphState:
                agent = MobileSecurityAgent()
                agent_state = AgentState(goal=state.get("goal", ""))
                result = agent.run(agent_state)
                state["execution_log"] = result.execution_log
                state["final_answer"] = result.final_answer
                state["is_complete"] = True
                return state

            def pipeline_node(state: SecurityGraphState) -> SecurityGraphState:
                """Pipeline node: runs the full 4-stage Pipeline (Architecture -> Data Sources -> External Connections -> Vulnerability Discovery)."""
                agent = MobileSecurityAgent()
                agent_state = AgentState(goal=state.get("goal", ""))
                result = agent.run(agent_state)
                state["execution_log"] = result.execution_log
                state["final_answer"] = result.final_answer
                state["is_complete"] = True
                state["context"] = result.context
                return state

            def route_security(state: SecurityGraphState) -> str:
                return state.get("agent_type", "audit")

            workflow = StateGraph(SecurityGraphState)
            workflow.add_node("pentest", pentest_node)
            workflow.add_node("audit", audit_node)
            workflow.add_node("reversing", reversing_node)
            workflow.add_node("mobile", mobile_node)
            workflow.add_node("pipeline", pipeline_node)

            workflow.set_conditional_entry_point(route_security, {
                "pentest": "pentest",
                "audit": "audit",
                "reversing": "reversing",
                "mobile": "mobile",
                "pipeline": "pipeline",
            })
            workflow.add_edge("pentest", END)
            workflow.add_edge("audit", END)
            workflow.add_edge("reversing", END)
            workflow.add_edge("mobile", END)
            workflow.add_edge("pipeline", END)

            self.security_graph = workflow.compile()
            self.logger.info("Security sub-graph built successfully")

        except Exception as e:
            self.logger.warning(f"تعذر بناء security sub-graph: {e}")
            self.security_graph = None

    def run(self, goal: str, max_iterations: int = 20) -> Dict[str, Any]:
        """
        تشغيل المهمة كاملة
        
        يكتشف تلقائياً ما إذا كانت المهمة أمنية ويوجهها للوكيل المناسب.
        """
        self.logger.info(f"Starting task: {goal}")

        # فحص ما إذا كانت المهمة أمنية
        if self.security_agents_enabled and is_security_task(goal):
            self.logger.info("Detected security task — routing to security agent")
            return self._run_security(goal, max_iterations)

        if self.use_langgraph and self.graph:
            return self._run_with_langgraph(goal, max_iterations)
        else:
            return self._run_manual(goal, max_iterations)

    def _run_with_langgraph(self, goal: str, max_iterations: int) -> Dict[str, Any]:
        """التشغيل عبر LangGraph"""
        initial_state = AgentState(goal=goal, max_iterations=max_iterations)
        try:
            result = self.graph.invoke(initial_state.to_dict())
            return result
        except Exception as e:
            self.logger.error(f"LangGraph error: {e}")
            return self._run_manual(goal, max_iterations)

    def _run_manual(self, goal: str, max_iterations: int) -> Dict[str, Any]:
        """التشغيل اليدوي (بديل LangGraph)"""
        state = AgentState(goal=goal, max_iterations=max_iterations)

        # 1. التخطيط
        self.logger.info("Phase: Planning")
        state = self.planner.run(state)

        # 2. حلقة التنفيذ والتحقق
        while not state.is_complete and state.current_iteration < max_iterations:
            if state.current_step_index >= len(state.plan):
                state.is_complete = True
                break

            # التنفيذ
            self.logger.info(
                f"Iteration {state.current_iteration}: "
                f"Executing step {state.current_step_index + 1}/{len(state.plan)}"
            )
            state = self.executor.run(state)

            # التحقق
            state = self.verifier.run(state)

        if not state.final_answer:
            state.final_answer = (
                f"اكتملت المهمة. تم تنفيذ {len(state.execution_log)} إجراء. "
                f"التقدم: {state.progress_percentage}%"
            )

        return state.to_dict()

    def _run_security(self, goal: str, max_iterations: int) -> Dict[str, Any]:
        """تشغيل مهمة أمنية عبر SecurityAgentRouter."""
        self.logger.info(f"Running security task: {goal}")

        if self.security_graph:
            try:
                agent_type = self.security_router.detect_agent_type(goal)
                self.logger.info(f"Detected security agent type: {agent_type}")
                result = self.security_graph.invoke({
                    "goal": goal,
                    "agent_type": agent_type,
                    "execution_log": [],
                    "is_complete": False,
                })
                return result
            except Exception as e:
                self.logger.error(f"Security graph error: {e}")

        #Fallback: استخدام SecurityAgentRouter مباشرة
        result = self.security_router.run(goal)
        return result

    def get_status(self) -> Dict[str, Any]:
        """حالة المنسق"""
        return {
            "use_langgraph": self.use_langgraph,
            "security_agents_enabled": self.security_agents_enabled,
            "security_graph": self.security_graph is not None,
            "planner": str(self.planner),
            "executor": str(self.executor),
            "verifier": str(self.verifier),
            "security_router": str(self.security_router),
        }

    def list_available_agents(self) -> Dict[str, str]:
        """قائمة جميع الوكلاء المتاحين."""
        agents = {
            "planner": "PlannerAgent — وكيل التخطيط",
            "executor": "ExecutionAgent — وكيل التنفيذ",
            "verifier": "VerificationAgent — وكيل التحقق",
        }
        if self.security_agents_enabled:
            agents.update({
                "security_pentest": "SecurityPentestAgent — وكيل اختبار الاختراق",
                "security_audit": "SecurityAuditAgent — وكيل تدقيق الكود (SAST)",
                "security_reversing": "SecurityReversingAgent — وكيل الهندسة العكسية",
                "security_mobile": "MobileSecurityAgent — وكيل فحص تطبيقات الهاتف",
                "security_pipeline": "MobileSecurityAgent (Pipeline) — وكيل Pipeline كامل (4 مراحل: تحليل المعمارية، تتبع مصادر البيانات، الاتصالات الخارجية، اكتشاف الثغرات)",
            })
        return agents
