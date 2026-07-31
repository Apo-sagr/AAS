# ============================================================
# modules/planner.py — وحدة التخطيط (Planner Module)
# تحاكي وحدة التخطيط في Manus AI
# ============================================================
"""وحدة التخطيط — تفكك الأهداف عالية المستوى إلى خطوات مرقمة"""

import json
import logging
from typing import List, Dict, Any, Optional
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage

logger = logging.getLogger(__name__)


# قالب وحدة التخطيط (مستوحى من system prompt المسرب)
PLANNER_SYSTEM_PROMPT = """أنت وحدة التخطيط (Planner Module) في نظام وكيل ذكاء اصطناعي.

مهمتك هي تفكيك الهدف عالي المستوى إلى قائمة مرقمة من الخطوات القابلة للتنفيذ.

قواعد التخطيط:
1. كل خطوة يجب أن تكون محددة وواضحة وقابلة للتنفيذ
2. استخدم ترقيم متسلسل لكل خطوة (1, 2, 3, ...)
3. كل خطوة يجب أن تأخذ في الاعتبار الحالة الحالية والتأمل
4. خطوات التنفيذ ممثلة برموز زائفة مرقمة
5. تحدث الخطوات فقط عندما يتغير الهدف العام للمهمة
6. يجب إكمال جميع الخطوات المخطط لها والوصول إلى الخطوة النهائية عند الاكتمال
7. تُقدم خطط المهام كأحداث في تدفق الأحداث
8. التخطيط اللاحق يأخذ الأسبقية على ملف todo.md الذي يحتوي على مزيد من التفاصيل

أرجع الخطة بتنسيق JSON:
{
  "steps": [
    {"id": 1, "description": "وصف الخطوة", "status": "pending"},
    {"id": 2, "description": "وصف الخطوة", "status": "pending"}
  ]
}
"""


class PlannerModule:
    """وحدة التخطيط — تفكك المهام إلى خطوات"""

    def __init__(self, llm: BaseChatModel):
        self.llm = llm

    def create_plan(self, goal: str, context: str = "") -> Dict[str, Any]:
        """
        إنشاء خطة من خطوات مرقمة لتحقيق الهدف.

        Args:
            goal: الهدف عالي المستوى
            context: سياق إضافي (الحالة الحالية، المعلومات المتاحة)

        Returns:
            خطة كقاموس يحتوي على الخطوات
        """
        messages = [
            SystemMessage(content=PLANNER_SYSTEM_PROMPT),
            HumanMessage(content=f"الهدف: {goal}\n\nالسياق: {context}\n\nأنشئ خطة من خطوات مرقمة.")
        ]

        try:
            response = self.llm.invoke(messages)
            plan = self._parse_plan(response.content)
            logger.info(f"تم إنشاء خطة بـ {len(plan.get('steps', []))} خطوات")
            return plan
        except Exception as e:
            logger.error(f"خطأ في إنشاء الخطة: {e}")
            return {"steps": [], "error": str(e)}

    def update_plan(self, current_plan: Dict[str, Any], completed_steps: List[int],
                    new_info: str = "") -> Dict[str, Any]:
        """
        تحديث الخطة بناءً على الخطوات المكتملة والمعلومات الجديدة.

        Args:
            current_plan: الخطة الحالية
            completed_steps: قائمة أرقام الخطوات المكتملة
            new_info: معلومات جديدة قد تؤثر على الخطة

        Returns:
            الخطة المحدثة
        """
        steps_str = json.dumps(current_plan, ensure_ascii=False, indent=2)
        completed_str = ", ".join(str(s) for s in completed_steps)

        prompt = f"""
الخطة الحالية:
{steps_str}

الخطوات المكتملة: {completed_str}
المعلومات الجديدة: {new_info}

حدّث الخطة بناءً على التقدم الحالي. أضف أو عدّل الخطوات حسب الحاجة.
أرجع الخطة المحدثة بنفس تنسيق JSON.
"""
        messages = [
            SystemMessage(content=PLANNER_SYSTEM_PROMPT),
            HumanMessage(content=prompt)
        ]

        try:
            response = self.llm.invoke(messages)
            return self._parse_plan(response.content)
        except Exception as e:
            logger.error(f"خطأ في تحديث الخطة: {e}")
            return current_plan

    def get_next_step(self, plan: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        الحصول على الخطوة التالية غير المكتملة.

        Args:
            plan: الخطة الحالية

        Returns:
            الخطوة التالية أو None إذا اكتملت جميع الخطوات
        """
        for step in plan.get("steps", []):
            if step.get("status") == "pending":
                return step
        return None

    def _parse_plan(self, text: str) -> Dict[str, Any]:
        """تحليل استجابة LLM إلى خطة"""
        # محاولة استخراج JSON
        try:
            # البحث عن JSON في النص
            start = text.find('{')
            end = text.rfind('}') + 1
            if start != -1 and end != -1:
                json_str = text[start:end]
                return json.loads(json_str)
        except json.JSONDecodeError:
            pass

        # إذا فشل، إنشاء خطة بسيطة من النص
        lines = [l.strip() for l in text.split('\n') if l.strip() and l[0].isdigit()]
        steps = []
        for line in lines:
            # إزالة الترقيم
            desc = line.lstrip('0123456789. )')
            if desc:
                steps.append({"id": len(steps) + 1, "description": desc, "status": "pending"})

        return {"steps": steps}
