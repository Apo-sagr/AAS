# ============================================================
# agents/code_agent.py — وكيل البرمجة
# ============================================================
"""
وكيل البرمجة (Code Agent)
=========================
يكمل دور CodeAct بتخصصات إضافية:
1. كتابة الكود بناءً على المواصفات
2. تنفيذ الكود واكتشاف الأخطاء
3. إصلاح الأخطاء تلقائياً
4. مراجعة الكود (Code Review)
5. اختبار الكود (Testing)
6. توثيق الكود (Documentation)
7. رفع الكود إلى GitHub
"""

from __future__ import annotations
import logging
import os
import re
import subprocess
from typing import List, Dict, Any, Optional
from .base_agent import BaseAgent

logger = logging.getLogger(__name__)


class CodeAgent(BaseAgent):
    """
    وكيل البرمجة المتخصص
    ---------------------
    يكتب، ينفذ، يكتشف الأخطاء، يصلح، ويراجع الكود
    """

    def __init__(
        self,
        model_name: Optional[str] = None,
        base_url: Optional[str] = None,
        api_key: Optional[str] = None,
        temperature: float = 0.1,
        max_tokens: int = 8000,
        provider: str = "",
        sandbox_dir: str = "/tmp/manus_code_sandbox",
    ):
        super().__init__(model_name, base_url, api_key, temperature, max_tokens, provider)
        self.name = "CodeAgent"
        self.description = "وكيل البرمجة — يكتب، ينفذ، يكتشف الأخطاء، يصلح، ويراجع الكود"
        self.sandbox_dir = sandbox_dir
        self.max_fix_attempts = 3

    def run(self, task: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        تشغيل مهمة البرمجة.

        Args:
            task: وصف المهمة البرمجية
            context: سياق إضافي (مثل كود موجود، لغة البرمجة المطلوبة)

        Returns:
            نتيجة المهمة مع الكود المُنشأ
        """
        logger.info(f"💻 بدء مهمة البرمجة: {task[:100]}...")

        # تجهيز بيئة العمل
        os.makedirs(self.sandbox_dir, exist_ok=True)

        result = {
            "agent": self.name,
            "task": task,
            "files_created": [],
            "errors": [],
            "is_complete": False,
        }

        try:
            # تحديد لغة البرمجة
            language = self._detect_language(task, context)

            # الخطوة 1: كتابة الكود
            code = self._generate_code(task, language, context)

            # الخطوة 2: حفظ الكود
            file_path = self._save_code(code, language, task)
            result["files_created"].append(file_path)

            # الخطوة 3: تنفيذ الكود واكتشاف الأخطاء
            if language in ("python", "python3"):
                execution_result = self._execute_and_fix(code, file_path, language)
                result["execution_output"] = execution_result.get("output", "")
                result["errors"].extend(execution_result.get("errors", []))

            # الخطوة 4: مراجعة الكود
            review = self._review_code(code, language)
            result["code_review"] = review

            # الخطوة 5: توثيق الكود
            docs = self._generate_docs(code, language)
            result["documentation"] = docs

            result["code"] = code
            result["language"] = language
            result["is_complete"] = True

        except Exception as e:
            logger.error(f"خطأ في وكيل البرمجة: {e}")
            result["errors"].append(str(e))

        return result

    def _detect_language(self, task: str, context: Optional[Dict[str, Any]]) -> str:
        """تحديد لغة البرمجة المطلوبة"""
        if context and context.get("language"):
            return context["language"].lower()

        task_lower = task.lower()
        language_keywords = {
            "python": ["python", "بايثون", "script", "سكربت"],
            "javascript": ["javascript", "js", "node"],
            "typescript": ["typescript", "ts"],
            "java": ["java", "جافا"],
            "go": ["golang", "go"],
            "rust": ["rust"],
            "bash": ["bash", "shell", "سكريبت"],
            "sql": ["sql", "قاعدة بيانات", "query"],
        }

        for lang, keywords in language_keywords.items():
            if any(kw in task_lower for kw in keywords):
                return lang

        return "python"  # افتراضي

    def _generate_code(self, task: str, language: str, context: Optional[Dict[str, Any]]) -> str:
        """توليد الكود باستخدام LLM"""
        language_names = {
            "python": "Python", "javascript": "JavaScript", "typescript": "TypeScript",
            "java": "Java", "go": "Go", "rust": "Rust", "bash": "Bash", "sql": "SQL",
        }

        lang_display = language_names.get(language, language)

        prompt = f"""أنت مبرمج محترف. اكتب كود {lang_display} كامل ومكتمل يحقق المطلوب التالي:

{task}

{f'السياق الإضافي: {context}' if context else ''}

متطلبات:
- كود نظيف مع تعليقات بالعربية
- معالجة الأخطاء (try/except)
- اتبع أفضل الممارسات (PEP 8 لـ Python)
- لا تستخدم مكتبات غير موجودة مسبقاً

اكتب الكود فقط بدون أي نص إضافي. استخدم علامات ``` للبدء والانتهاء."""

        response = self._invoke_llm(prompt, max_tokens=self.max_tokens)

        # استخراج الكود من الرد
        code = self._extract_code(response, language)
        return code

    def _extract_code(self, text: str, language: str) -> str:
        """استخراج الكود من نص الرد"""
        # محاولة استخراج من علامات markdown
        patterns = [
            rf"```{language}\s*(.*?)```",
            r"```\s*(.*?)```",
            r"```python\s*(.*?)```",
            r"```javascript\s*(.*?)```",
        ]

        for pattern in patterns:
            match = re.search(pattern, text, re.DOTALL)
            if match:
                code = match.group(1).strip()
                # إزالة علامات البداية والنهاية إن وجدت
                if code.startswith("```"):
                    code = code.split("\n", 1)[-1] if "\n" in code else code[3:]
                if code.endswith("```"):
                    code = code[:-3].rstrip()
                return code

        # إذا لم نجد علامات، نرجع النص كاملاً
        return text.strip()

    def _save_code(self, code: str, language: str, task: str) -> str:
        """حفظ الكود في ملف"""
        extensions = {
            "python": ".py", "javascript": ".js", "typescript": ".ts",
            "java": ".java", "go": ".go", "rust": ".rs", "bash": ".sh", "sql": ".sql",
        }
        ext = extensions.get(language, ".txt")

        # توليد اسم ملف من المهمة
        safe_name = re.sub(r'[^\w\s]', '', task[:30]).replace(' ', '_').lower()
        file_path = os.path.join(self.sandbox_dir, f"{safe_name}{ext}")

        with open(file_path, "w", encoding="utf-8") as f:
            f.write(code)

        logger.info(f"تم حفظ الكود: {file_path}")
        return file_path

    def _execute_and_fix(self, code: str, file_path: str, language: str) -> Dict[str, Any]:
        """تنفيذ الكود وإصلاح الأخطاء تلقائياً"""
        result = {"output": "", "errors": []}

        for attempt in range(self.max_fix_attempts):
            try:
                proc = subprocess.run(
                    ["python3", file_path],
                    capture_output=True,
                    text=True,
                    timeout=60,
                    cwd=self.sandbox_dir,
                )

                if proc.returncode == 0:
                    result["output"] = proc.stdout
                    logger.info(f"✅ تم تنفيذ الكود بنجاح (محاولة {attempt + 1})")
                    break
                else:
                    error_msg = proc.stderr
                    result["errors"].append(f"محاولة {attempt + 1}: {error_msg[:300]}")
                    logger.warning(f"خطأ في التنفيذ (محاولة {attempt + 1}): {error_msg[:200]}")

                    # محاولة إصلاح
                    if attempt < self.max_fix_attempts - 1:
                        fixed_code = self._fix_code(code, error_msg)
                        with open(file_path, "w", encoding="utf-8") as f:
                            f.write(fixed_code)
                        code = fixed_code

            except subprocess.TimeoutExpired:
                result["errors"].append(f"انتهت مهلة التنفيذ في المحاولة {attempt + 1}")
                break
            except Exception as e:
                result["errors"].append(f"خطأ غير متوقع: {e}")
                break

        return result

    def _fix_code(self, code: str, error_message: str) -> str:
        """إصلاح الكود بناءً على رسالة الخطأ"""
        prompt = (
            f"لديك كود Python التالي产生了 خطأ:\n\n{code}\n\n"
            f"رسالة الخطأ:\n{error_message[:500]}\n\n"
            f"صلح الكود وأعد كتابته كاملاً. اكتب الكود المُصلح فقط بدون شرح."
        )

        response = self._invoke_llm(prompt, max_tokens=4000)
        return self._extract_code(response, "python")

    def _review_code(self, code: str, language: str) -> str:
        """مراجعة الكود"""
        prompt = (
            f"راجع كود {language} التالي وأعطِ ملاحظاتك:\n\n{code}\n\n"
            f"قيم الكود من حيث:\n"
            f"1. الجودة والوضوح\n"
            f"2. معالجة الأخطاء\n"
            f"3. الكفاءة والأداء\n"
            f"4. الأمان\n"
            f"5. أفضل الممارسات\n\n"
            f"أعطِ درجة من 10 لكل جانب مع ملاحظات مختصرة."
        )

        try:
            review = self._invoke_llm(prompt, max_tokens=2000)
            return review
        except Exception:
            return "فشل في مراجعة الكود"

    def _generate_docs(self, code: str, language: str) -> str:
        """توليد توثيق للكود"""
        prompt = (
            f"اكتب توثيق API لكود {language} التالي:\n\n{code}\n\n"
            f"اكتب:\n1. وصف عام\n2. قائمة الدوال/الطرق مع شرح كل واحدة\n"
            f"3. أمثلة استخدام\n\n"
            f"باللغة العربية."
        )

        try:
            docs = self._invoke_llm(prompt, max_tokens=2000)
            return docs
        except Exception:
            return "فشل في توليد التوثيق"
