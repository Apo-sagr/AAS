# ============================================================
# tools/codeact_tool.py — أداة CodeAct
# تنفذ كود Python ديناميكي (نهج CodeAct)
# ============================================================
"""أداة CodeAct — تنفيذ كود Python ديناميكي يحاكي Manus AI"""

import io
import sys
import traceback
import logging
from typing import Dict, Any
from langchain_core.tools import tool

logger = logging.getLogger(__name__)


@tool
def codeact_execute(code: str) -> str:
    """
    تنفيذ كود Python ديناميكي.
    هذا يحاكي نهج CodeAct في Manus AI حيث يكتب الوكيل
    وينفذ كود Python لإنجاز المهام.

    Args:
        code: كود Python المراد تنفيذه

    Returns:
        نتيجة التنفيذ (stdout + stderr + errors)
    """
    # التقاط الإخراج
    old_stdout = sys.stdout
    old_stderr = sys.stderr
    stdout_buffer = io.StringIO()
    stderr_buffer = io.StringIO()

    # متغيرات مشتركة للحفاظ على الحالة
    if not hasattr(codeact_execute, '_state'):
        codeact_execute._state = {}

    local_vars = dict(codeact_execute._state)

    sys.stdout = stdout_buffer
    sys.stderr = stderr_buffer

    try:
        # تنفيذ الكود
        exec_globals = {
            "__builtins__": __builtins__,
            "print": print,
            "len": len,
            "str": str,
            "int": int,
            "float": float,
            "list": list,
            "dict": dict,
            "set": set,
            "tuple": tuple,
            "range": range,
            "enumerate": enumerate,
            "zip": zip,
            "map": map,
            "filter": filter,
            "sorted": sorted,
            "reversed": reversed,
            "sum": sum,
            "min": min,
            "max": max,
            "abs": abs,
            "round": round,
            "type": type,
            "isinstance": isinstance,
            "open": open,
            "enumerate": enumerate,
        }

        exec(code, exec_globals, local_vars)

        # حفظ الحالة
        codeact_execute._state = {
            k: v for k, v in local_vars.items()
            if not k.startswith('_') and not callable(v) or k == 'result'
        }

        stdout_output = stdout_buffer.getvalue()
        stderr_output = stderr_buffer.getvalue()

        result = ""
        if stdout_output:
            result += f"📤 الإخراج:\n{stdout_output}\n"
        if stderr_output:
            result += f"⚠️ تحذيرات:\n{stderr_output}\n"

        # عرض المتغيرات الناتجة
        result_vars = {k: v for k, v in local_vars.items()
                      if k not in exec_globals and not k.startswith('_')}
        if result_vars:
            vars_str = "\n".join(
                f"  {k} = {repr(v)[:200]}"
                for k, v in result_vars.items()
                if not callable(v)
            )
            if vars_str:
                result += f"📊 المتغيرات الناتجة:\n{vars_str}\n"

        if not result:
            result = "✅ تم تنفيذ الكود بنجاح (لا يوجد إخراج)"

        return result

    except Exception as e:
        tb = traceback.format_exc()
        return f"❌ خطأ في تنفيذ الكود:\n{tb}"
    finally:
        sys.stdout = old_stdout
        sys.stderr = old_stderr


@tool
def codeact_install(package: str) -> str:
    """
    تثبيت حزمة Python داخل البيئة.

    Args:
        package: اسم الحزمة المراد تثبيتها

    Returns:
        رسالة تأكيد
    """
    import subprocess
    try:
        result = subprocess.run(
            ["pip", "install", package],
            capture_output=True, text=True, timeout=120
        )
        if result.returncode == 0:
            return f"✅ تم تثبيت {package} بنجاح"
        else:
            return f"❌ فشل التثبيت: {result.stderr}"
    except Exception as e:
        return f"❌ خطأ: {e}"


# قائمة أدوات CodeAct
CODEACT_TOOLS = [codeact_execute, codeact_install]
