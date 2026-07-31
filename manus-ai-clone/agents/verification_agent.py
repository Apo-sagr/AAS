"""
Verification Agent — وكيل التحقق
=================================
يتحقق من نتائج التنفيذ ويقرر ما إذا كان يجب المتابعة أو الإعادة.
"""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional

from .base_agent import BaseAgent
from .state import AgentState

VERIFIER_SYSTEM_PROMPT = """أنت وكيل التحقق (Verification Agent) في نظام يشبه Manus AI.

مهمتك: التحقق من أن الخطوات المنفذة أنجزت الهدف المطلوب بشكل صحيح.

قواعد التحقق:
1. قارن النتائج الفعلية بمعايير الإكمال المحددة
2. تحقق من عدم وجود أخطاء أو نتائج غير متوقعة
3. إذا كانت النتائج صحيحة، أقر المتابعة للخطوة التالية
4. إذا كانت هناك مشكلة، اقترح إصلاحاً
5. إذا اكتملت جميع الخطوات، أعلن اكتمال المهمة

أرجع النتيجة بصيغة JSON:
```json
{
  "verified": true/false,
  "issues": ["قائمة بالمشاكل إن وجدت"],
  "suggestion": "اقتراح للإصلاح أو المتابعة",
  "is_complete": true/false
}
```"""


class VerificationAgent(BaseAgent):
    """
    وكيل التحقق
    ------------
    يتحقق من نتائج التنفيذ ويقرر المتابعة.
    """

    def __init__(self, llm: Optional[Any] = None):
        super().__init__(
            name="verifier",
            llm=llm,
            system_prompt=VERIFIER_SYSTEM_PROMPT,
        )

    def _parse_verification(self, text: str) -> Dict[str, Any]:
        """تحليل استجابة التحقق"""
        json_match = re.search(r"```json\s*(.*?)```", text, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group(1))
            except json.JSONDecodeError:
                pass

        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass

        # تحليل مبسط
        verified = "verified\": true" in text.lower() or "صحيح" in text
        is_complete = "is_complete\": true" in text.lower() or "اكتمل" in text
        return {
            "verified": verified,
            "issues": [],
            "suggestion": text[:500],
            "is_complete": is_complete,
        }

    def run(self, state: AgentState) -> AgentState:
        """التحقق من حالة التنفيذ"""
        self.logger.info(f"Verifying — iteration {state.current_iteration}")

        # التحقق من اكتمال جميع الخطوات
        if state.current_step_index >= len(state.plan):
            state.is_complete = True
            state.add_message("verifier", "تمت جميع خطوات الخطة")
            return state

        # التحقق من الحد الأقصى للتكرارات
        if state.current_iteration >= state.max_iterations:
            state.is_complete = True
            state.final_answer = "تم الوصول للحد الأقصى من التكرارات"
            state.add_message("verifier", "تم الوصول للحد الأقصى من التكرارات")
            return state

        # التحقق من الأخطاء المتكررة
        recent_errors = [
            log for log in state.execution_log[-3:]
            if not log.get("success", True)
        ]
        if len(recent_errors) >= 3:
            state.add_error("ثلاثة أخطاء متتالية — إيقاف")
            state.is_complete = True
            state.final_answer = "توقفت بسبب أخطاء متكررة"
            return state

        # تحقق عبر LLM
        history = "\n".join(
            f"- الخطوة: {log['step']}\n  الأداة: {log['tool']}\n  النتيجة: {log['result'][:300]}\n  نجح: {log.get('success', True)}"
            for log in state.execution_log[-5:]
        )

        messages = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": f"""الهدف: {state.goal}

الخطة ({len(state.plan)} خطوات):
{json.dumps([{'id': s.get('id'), 'desc': s.get('description'), 'status': s.get('status')} for s in state.plan], ensure_ascii=False, indent=2)}

آخر 5 إجراءات:
{history}

الأخطاء: {state.errors[-3:] if state.errors else 'لا يوجد'}

تحقق من التقدم وقرر ما إذا كان يجب المتابعة."""},
        ]

        try:
            response = self._call_llm(messages)
            result = self._parse_verification(response)

            state.verification_results.append(result)

            if result.get("is_complete"):
                state.is_complete = True
                state.final_answer = result.get("suggestion", "اكتملت المهمة")
            elif not result.get("verified"):
                state.add_error(result.get("suggestion", "فشل التحقق"))

            state.add_message("verifier", response[:500])

        except Exception as e:
            state.add_error(f"خطأ في التحقق: {e}")
            self.logger.error(f"Verification error: {e}")

        state.current_iteration += 1
        return state
