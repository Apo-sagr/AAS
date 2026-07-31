"""
اختبارات الوكلاء (Agent Tests)
===============================
يختبر الوكلاء الثلاثة والمنسق.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock


class MockLLM:
    """LLM وهمي للاختبار"""
    def __init__(self, responses=None):
        self.responses = responses or []
        self.calls = []

    def invoke(self, messages):
        self.calls.append(messages)
        if self.responses:
            return Mock(content=self.responses.pop(0))
        return Mock(content="استجابة وهمية")


class TestPlannerAgent:
    def test_planner_creates_plan(self):
        from agents.planner_agent import PlannerAgent
        from agents.state import AgentState

        mock_llm = MockLLM(['```json\n{"steps": [{"id": 1, "description": "خطوة 1", "tools": ["file_read"], "criteria": "اكتمل"}]}\n```'])
        planner = PlannerAgent(llm=mock_llm)
        state = AgentState(goal="مهمة تجريبية")

        result = planner.run(state)
        assert len(result.plan) >= 1
        assert result.plan[0]["status"] == "pending"


class TestExecutionAgent:
    def test_executor_runs_step(self):
        from agents.execution_agent import ExecutionAgent
        from agents.state import AgentState

        mock_llm = MockLLM(['```json\n{"tool": "shell_exec", "args": {"command": "echo test"}}\n```'])

        from tools.shell_tools import SHELL_TOOLS
        executor = ExecutionAgent(llm=mock_llm, tools=SHELL_TOOLS)

        state = AgentState(goal="اختبار")
        state.plan = [{"id": 1, "description": "شغل echo", "tools": ["shell_exec"], "status": "pending"}]
        state.current_step_index = 0

        result = executor.run(state)
        assert len(result.execution_log) >= 1


class TestVerificationAgent:
    def test_verifier_checks_completion(self):
        from agents.verification_agent import VerificationAgent
        from agents.state import AgentState

        mock_llm = MockLLM(['```json\n{"verified": true, "issues": [], "suggestion": "متابعة", "is_complete": false}\n```'])
        verifier = VerificationAgent(llm=mock_llm)

        state = AgentState(goal="اختبار")
        state.plan = [{"status": "completed"}, {"status": "pending"}]
        state.current_step_index = 1
        state.execution_log = [{"step": "test", "tool": "shell_exec", "result": "ok", "success": True}]

        result = verifier.run(state)
        assert len(result.verification_results) >= 1
        assert result.current_iteration == 1


class TestCoordinator:
    def test_coordinator_initialization(self):
        from agents.coordinator import MultiAgentCoordinator
        coordinator = MultiAgentCoordinator(use_langgraph=False)
        assert coordinator.planner is not None
        assert coordinator.executor is not None
        assert coordinator.verifier is not None
