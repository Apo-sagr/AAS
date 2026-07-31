# ============================================================
# tools/shell_tools.py — أدوات Shell
# تحاكي أدوات Manus: shell_exec, shell_view, shell_wait,
# shell_write_to_process, shell_kill_process
# ============================================================
"""أدوات Shell — تحاكي أدوات Manus AI للأوامر"""

import subprocess
import signal
import time
import logging
from typing import Dict, Any, Optional
from langchain_core.tools import tool

logger = logging.getLogger(__name__)

# تخزين العمليات النشطة
_active_processes: Dict[str, subprocess.Popen] = {}


@tool
def shell_exec(command: str, working_dir: str = ".", timeout: int = 60) -> str:
    """
    تنفيذ أمر في shell. يستخدم bash -c.

    Args:
        command: الأمر المراد تنفيذه
        working_dir: دليل العمل (افتراضي الدليل الحالي)
        timeout: المهلة الزمنية بالثواني (افتراضي 60)

    Returns:
        نتيجة التنفيذ (stdout + stderr)
    """
    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=working_dir
        )

        output = ""
        if result.stdout:
            output += result.stdout
        if result.stderr:
            output += f"\n[STDERR]\n{result.stderr}"

        return f"$ {command}\n[Exit Code: {result.returncode}]\n{output}"

    except subprocess.TimeoutExpired:
        return f"$ {command}\n❌ انتهت المهلة الزمنية ({timeout} ثانية)"
    except Exception as e:
        return f"$ {command}\n❌ خطأ: {e}"


@tool
def shell_view(session_name: str = "default") -> str:
    """
    عرض حالة الجلسة الطرفية الحالية والعمليات النشطة.

    Args:
        session_name: اسم الجلسة (افتراضي "default")

    Returns:
        حالة الجلسة والعمليات
    """
    if not _active_processes:
        return "📋 لا توجد عمليات نشطة حالياً."

    output_lines = ["📋 العمليات النشطة:"]
    for pid, proc in _active_processes.items():
        status = "يعمل" if proc.poll() is None else f"انتهى (code: {proc.returncode})"
        output_lines.append(f"  PID: {pid} | الحالة: {status} | الأمر: {proc.args}")

    return '\n'.join(output_lines)


@tool
def shell_wait(process_id: str, timeout: int = 30) -> str:
    """
    انتظار انتهاء عملية خلفية وجلب نتيجتها.

    Args:
        process_id: معرف العملية المراد انتظارها
        timeout: المهلة الزمنية بالثواني

    Returns:
        نتيجة العملية
    """
    if process_id not in _active_processes:
        return f"❌ العملية غير موجودة: {process_id}"

    proc = _active_processes[process_id]
    try:
        stdout, stderr = proc.communicate(timeout=timeout)

        output = ""
        if stdout:
            output += stdout
        if stderr:
            output += f"\n[STDERR]\n{stderr}"

        return f"✅ انتهت العملية {process_id} (exit code: {proc.returncode})\n{output}"

    except subprocess.TimeoutExpired:
        return f"⏳ العملية {process_id} لا تزال تعمل بعد {timeout} ثانية"


@tool
def shell_write_to_process(process_id: str, input_text: str) -> str:
    """
    إرسال مدخلات إلى عملية تفاعلية تعمل في الخلفية.

    Args:
        process_id: معرف العملية
        input_text: النص المراد إرساله

    Returns:
        رسالة تأكيد
    """
    if process_id not in _active_processes:
        return f"❌ العملية غير موجودة: {process_id}"

    proc = _active_processes[process_id]
    if proc.poll() is not None:
        return f"❌ العملية {process_id} قد انتهت بالفعل"

    try:
        if proc.stdin:
            proc.stdin.write(input_text + "\n")
            proc.stdin.flush()
            return f"✅ تم إرسال المدخلات إلى العملية {process_id}"
        else:
            return f"❌ العملية {process_id} لا تدعم المدخلات"
    except Exception as e:
        return f"❌ خطأ في إرسال المدخلات: {e}"


@tool
def shell_kill_process(process_id: str) -> str:
    """
    إنهاء عملية تعمل في الخلفية.

    Args:
        process_id: معرف العملية المراد إنهاؤها

    Returns:
        رسالة تأكيد
    """
    if process_id not in _active_processes:
        return f"❌ العملية غير موجودة: {process_id}"

    proc = _active_processes[process_id]
    try:
        proc.terminate()
        time.sleep(1)
        if proc.poll() is None:
            proc.kill()

        del _active_processes[process_id]
        return f"✅ تم إنهاء العملية {process_id}"
    except Exception as e:
        return f"❌ خطأ في إنهاء العملية: {e}"


@tool
def shell_exec_background(command: str, working_dir: str = ".") -> str:
    """
    تشغيل أمر في الخلفية وإرجاع معرف العملية.

    Args:
        command: الأمر المراد تشغيله
        working_dir: دليل العمل

    Returns:
        معرف العملية
    """
    import os
    import random
    process_id = f"proc_{int(time.time())}_{random.randint(1000, 9999)}"

    try:
        proc = subprocess.Popen(
            command,
            shell=True,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            cwd=working_dir
        )
        _active_processes[process_id] = proc
        return f"🚀 تم تشغيل الأمر في الخلفية. معرف العملية: {process_id}\nاستخدم shell_wait لانتظار النتيجة أو shell_view لعرض الحالة"
    except Exception as e:
        return f"❌ خطأ في تشغيل الأمر: {e}"


# قائمة كل أدوات Shell
SHELL_TOOLS = [
    shell_exec, shell_view, shell_wait,
    shell_write_to_process, shell_kill_process, shell_exec_background
]
