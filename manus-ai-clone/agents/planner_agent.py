"""
Planner Agent — وكيل التخطيط
=============================
يحلل المهمة، يفصلها إلى خطوات، وينشئ خطة تنفيذ.
"""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional

from .base_agent import BaseAgent
from .state import AgentState

PLANNER_SYSTEM_PROMPT = """أنت وكيل التخطيط (Planner Agent) في نظام يشبه Manus AI.

مهمتك: تحليل هدف المستخدم وتقسيمه إلى خطة تنفيذ واضحة ومفصلة.

قواعد التخطيط:
1. قسّم المهمة إلى خطوات صغيرة وقابلة للتنفيذ
2. رتّب الخطوات منطقياً (كل خطوة تبني على السابقة)
3. لكل خطوة: وصف واضح، الأدوات المتوقعة، ومعايير الإكمال
4. كن واقعياً — لا تفترض إمكانيات غير متاحة
5. ابدأ دائماً بفهم المهمة وجمع المعلومات اللازمة
6. انتهِ دائماً بخطوة تحقق ومراجعة

أرجع الخطة بصيغة JSON فقط:
```json
{
  "steps": [
    {
      "id": 1,
      "description": "وصف الخطوة",
      "tools": ["tool_name"],
      "criteria": "معيار الإكمال"
    }
  ]
}
```"""


class PlannerAgent(BaseAgent):
    """
    وكيل التخطيط
    -------------
    يحلل الهدف ويقسمه إلى خطوات قابلة للتنفيذ.
    """

    def __init__(self, llm: Optional[Any] = None, knowledge_module=None):
        super().__init__(
            name="planner",
            llm=llm,
            system_prompt=PLANNER_SYSTEM_PROMPT,
        )
        self.knowledge = knowledge_module

    def _parse_plan(self, text: str) -> List[Dict[str, Any]]:
        """تحليل الخطة من استجابة LLM"""
        # محاولة استخراج JSON
        json_match = re.search(r"```json\s*(.*?)```", text, re.DOTALL)
        if json_match:
            try:
                data = json.loads(json_match.group(1))
                steps = data.get("steps", [])
                for i, step in enumerate(steps):
                    step.setdefault("id", i + 1)
                    step["status"] = "pending"
                return steps
            except json.JSONDecodeError:
                pass

        # محاولة JSON مباشرة
        try:
            data = json.loads(text)
            steps = data.get("steps", [])
            for i, step in enumerate(steps):
                step.setdefault("id", i + 1)
                step["status"] = "pending"
            return steps
        except json.JSONDecodeError:
            pass

        # محاولة استخراج سطر بسطر
        steps = []
        for line in text.split("\n"):
            line = line.strip()
            if re.match(r"^\d+\.\s+", line):
                desc = re.sub(r"^\d+\.\s+", "", line)
                steps.append({
                    "id": len(steps) + 1,
                    "description": desc,
                    "tools": [],
                    "criteria": "",
                    "status": "pending",
                })
        return steps

    def run(self, state: AgentState) -> AgentState:
        """إنشاء أو تحديث الخطة"""
        self.logger.info(f"Planning for goal: {state.goal}")

        # جمع المعرفة ذات الصلة
        context = ""
        if self.knowledge:
            try:
                relevant = self.knowledge.get_relevant_knowledge(state.goal)
                if relevant:
                    context = "\n".join(relevant)
            except Exception as e:
                self.logger.warning(f"فشل الحصول على المعرفة: {e}")

        messages = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": f"الهدف: {state.goal}\n\nالمعرفة ذات الصلة:\n{context}\n\nأنشئ خطة تنفيذ مفصلة."},
        ]

        try:
            response = self._call_llm(messages)
            state.plan = self._parse_plan(response)
            state.current_step_index = 0
            state.add_message("planner", f"تم إنشاء خطة من {len(state.plan)} خطوات")
            self.logger.info(f"Plan created with {len(state.plan)} steps")
        except Exception as e:
            state.add_error(f"خطأ في التخطيط: {e}")
            self.logger.error(f"Planning error: {e}")

        return state
