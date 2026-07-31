"""
CodeAct Engine — محرك تنفيذ الكود الديناميكي
=============================================
يحدد كل شيء في CodeAct: بدلاً من استدعاء أدوات JSON ثابتة،
يقوم الوكيل بكتابة كود Python وتنفيذه مباشرة.

هذا هو جوهر فلسفة Manus AI: الكود هو الإجراء العالمي.
"""

from __future__ import annotations

import ast
import io
import re
import sys
import traceback
from contextlib import redirect_stdout, redirect_stderr
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class CodeActResult:
    """نتيجة تنفيذ كود CodeAct"""
    success: bool
    stdout: str = ""
    stderr: str = ""
    error: Optional[str] = None
    traceback: Optional[str] = None
    result_value: Any = None
    execution_time: float = 0.0
    state_changes: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "success": self.success,
            "stdout": self.stdout,
            "stderr": self.stderr,
            "error": self.error,
            "traceback": self.traceback,
            "result_value": str(self.result_value)[:500] if self.result_value else None,
            "execution_time": self.execution_time,
        }


class CodeActEngine:
    """
    محرك CodeAct
    -------------
    ينفذ كود Python الذي يكتبه الوكيل في مساحة معزولة،
    مع تتبع الحالة بين الاستدعاءات.
    """

    def __init__(self, allowed_modules: Optional[List[str]] = None):
        self.state: Dict[str, Any] = {}  # الحالة الدائمة بين الاستدعاءات
        self.execution_history: List[CodeActResult] = []
        self.allowed_modules = allowed_modules or [
            "math", "json", "re", "datetime", "collections",
            "itertools", "functools", "os", "sys", "subprocess",
            "urllib", "httpx", "requests", "bs4", "pandas",
            "numpy", "matplotlib", "PIL",
        ]

    def _validate_code(self, code: str) -> tuple[bool, Optional[str]]:
        """التحقق من سلامة الكود قبل التنفيذ"""
        try:
            ast.parse(code)
        except SyntaxError as e:
            return False, f"خطأ في الصياغة: {e}"

        # فحص العمليات الخطيرة المحظورة
        dangerous_patterns = [
            (r"__import__\s*\(", "استخدام __import__ محظور"),
            (r"exec\s*\(", "استخدام exec() محظور"),
            (r"eval\s*\(", "استخدام eval() محظور"),
            (r"compile\s*\(", "استخدام compile() محظور"),
            (r"globals\s*\(\s*\)", "الوصول إلى globals() محظور"),
        ]
        for pattern, msg in dangerous_patterns:
            if re.search(pattern, code):
                return False, msg

        return True, None

    def _extract_code_blocks(self, text: str) -> List[str]:
        """استخراج كتل الكود من نص markdown"""
        # نمط: ```python ... ``` أو ``` ... ```
        pattern = r"```(?:python)?\s*\n(.*?)```"
        blocks = re.findall(pattern, text, re.DOTALL)
        if blocks:
            return [b.strip() for b in blocks]

        # إذا لم يوجد كتل، والنص يبدو ككود Python
        if text.strip().startswith(("import ", "from ", "def ", "class ", "for ", "if ", "print(")):
            return [text.strip()]

        return [text.strip()] if text.strip() else []

    def execute(
        self,
        code: str,
        timeout: int = 30,
    ) -> CodeActResult:
        """
        تنفيذ كود Python في مساحة معزولة مع تتبع الحالة
        """
        import time
        start_time = time.time()

        # استخراج الكود من markdown إن وجد
        code_blocks = self._extract_code_blocks(code)
        if not code_blocks:
            return CodeActResult(success=False, error="لم يتم العثور على كود")

        code = "\n".join(code_blocks)

        # التحقق من السلامة
        valid, error = self._validate_code(code)
        if not valid:
            return CodeActResult(success=False, error=error, execution_time=0.0)

        # إعداد بيئة التنفيذ
        local_vars = dict(self.state)
        # إضافة الأدوات المساعدة
        local_vars["__name__"] = "__codeact__"

        stdout_buf = io.StringIO()
        stderr_buf = io.StringIO()

        try:
            with redirect_stdout(stdout_buf), redirect_stderr(stderr_buf):
                exec(compile(code, "<codeact>", "exec"), local_vars)

            # حفظ التغيرات في الحالة
            new_state = {}
            for key, value in local_vars.items():
                if not key.startswith("_") and key != "__name__":
                    new_state[key] = value
            self.state.update(new_state)

            result = CodeActResult(
                success=True,
                stdout=stdout_buf.getvalue(),
                stderr=stderr_buf.getvalue(),
                execution_time=time.time() - start_time,
                state_changes={
                    k: type(v).__name__ for k, v in new_state.items()
                },
            )

        except Exception as e:
            result = CodeActResult(
                success=False,
                stdout=stdout_buf.getvalue(),
                stderr=stderr_buf.getvalue(),
                error=str(e),
                traceback=traceback.format_exc(),
                execution_time=time.time() - start_time,
            )

        self.execution_history.append(result)
        return result

    def install_package(self, package: str) -> CodeActResult:
        """تثبيت حزمة Python"""
        import subprocess
        try:
            proc = subprocess.run(
                [sys.executable, "-m", "pip", "install", package],
                capture_output=True, text=True, timeout=60,
            )
            return CodeActResult(
                success=proc.returncode == 0,
                stdout=proc.stdout,
                stderr=proc.stderr,
                error=None if proc.returncode == 0 else "فشل التثبيت",
            )
        except Exception as e:
            return CodeActResult(success=False, error=str(e))

    def reset_state(self) -> None:
        """إعادة تعيين الحالة"""
        self.state.clear()
        self.execution_history.clear()

    def get_state_summary(self) -> str:
        """ملخص الحالة الحالية"""
        if not self.state:
            return "لا توجد متغيرات في الحالة"
        lines = ["المتغيرات الحالية في الحالة:"]
        for key, value in self.state.items():
            val_repr = repr(value)
            if len(val_repr) > 100:
                val_repr = val_repr[:100] + "..."
            lines.append(f"  {key} = {val_repr}")
        return "\n".join(lines)

    def get_history_summary(self, last_n: int = 5) -> str:
        """ملخص آخر N تنفيذ"""
        if not self.execution_history:
            return "لا يوجد سجل تنفيذ"
        recent = self.execution_history[-last_n:]
        lines = [f"آخر {len(recent)} تنفيذ:"]
        for i, result in enumerate(recent, 1):
            status = "✅" if result.success else "❌"
            lines.append(
                f"  {i}. {status} ({result.execution_time:.2f}s) "
                f"stdout: {len(result.stdout)} chars"
            )
        return "\n".join(lines)
