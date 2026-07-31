# ============================================================
# tools/file_tools.py — أدوات الملفات
# تحاكي أدوات Manus: file_read, file_write, file_str_replace,
# file_find_in_content, file_find_by_name
# ============================================================
"""أدوات الملفات — تحاكي أدوات Manus AI للملفات"""

import os
import re
import glob as glob_module
from typing import Optional, List, Dict, Any
from pathlib import Path
from langchain_core.tools import tool


@tool
def file_read(file_path: str, offset: int = 0, limit: int = -1) -> str:
    """
    قراءة محتوى ملف نصي. يرجع المحتوى كاملاً أو جزء منه.

    Args:
        file_path: مسار الملف المراد قراءته
        offset: رقم السطر الذي يبدأ القراءة منه (افتراضي 0)
        limit: عدد الأسطر المراد قراءتها (-1 للقراءة الكاملة)

    Returns:
        محتوى الملف كنص
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()

        if offset > 0:
            lines = lines[offset:]

        if limit > 0:
            lines = lines[:limit]

        content = ''.join(lines)

        # إضافة أرقام الأسطر
        numbered_lines = []
        for i, line in enumerate(lines, start=offset + 1):
            numbered_lines.append(f"{i:6d}\t{line.rstrip()}")
        numbered_content = '\n'.join(numbered_lines)

        return f"📄 محتوى الملف {file_path}:\n\n{numbered_content}"

    except FileNotFoundError:
        return f"❌ خطأ: الملف غير موجود: {file_path}"
    except Exception as e:
        return f"❌ خطأ في قراءة الملف: {e}"


@tool
def file_write(file_path: str, content: str, append: bool = False) -> str:
    """
    كتابة محتوى إلى ملف. إنشاء الملف إن لم يكن موجوداً.

    Args:
        file_path: مسار الملف المراد كتابته
        content: المحتوى المراد كتابته
        append: إذا كان True، يضيف المحتوى في النهاية بدلاً من الاستبدال الكامل

    Returns:
        رسالة تأكيد
    """
    try:
        # إنشاء الدليل الأب إن لم يكن موجوداً
        dir_path = os.path.dirname(file_path)
        if dir_path:
            os.makedirs(dir_path, exist_ok=True)

        mode = 'a' if append else 'w'
        with open(file_path, mode, encoding='utf-8') as f:
            f.write(content)

        size = os.path.getsize(file_path)
        action = "إضافة إلى" if append else "كتابة"
        return f"✅ تم {action} الملف: {file_path} ({size} بايت)"

    except Exception as e:
        return f"❌ خطأ في كتابة الملف: {e}"


@tool
def file_str_replace(file_path: str, old_str: str, new_str: str) -> str:
    """
    استبدال نص داخل ملف. يستبدل أول ظهور للنص القديم بالنص الجديد.

    Args:
        file_path: مسار الملف
        old_str: النص المراد استبداله
        new_str: النص الجديد

    Returns:
        رسالة تأكيد
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        count = content.count(old_str)
        if count == 0:
            return f"❌ النص غير موجود في الملف: {old_str}"

        # استبدال الأول فقط
        new_content = content.replace(old_str, new_str, 1)

        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(new_content)

        return f"✅ تم استبدال النص في الملف: {file_path} ({count} ظهور موجود، تم استبدال 1)"

    except FileNotFoundError:
        return f"❌ الملف غير موجود: {file_path}"
    except Exception as e:
        return f"❌ خطأ في استبدال النص: {e}"


@tool
def file_find_in_content(file_path: str, pattern: str, flags: str = "") -> str:
    """
    البحث عن نمط (regex) داخل محتوى ملف.

    Args:
        file_path: مسار الملف
        pattern: نمط البحث (regex)
        flags: أعلام البحث (i = case-insensitive, m = multiline)

    Returns:
        الأسطر المطابقة
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()

        re_flags = 0
        if 'i' in flags:
            re_flags |= re.IGNORECASE
        if 'm' in flags:
            re_flags |= re.MULTILINE

        regex = re.compile(pattern, re_flags)

        matches = []
        for i, line in enumerate(lines, 1):
            if regex.search(line):
                matches.append(f"{i:6d}\t{line.rstrip()}")

        if matches:
            return f"🔍 تم العثور على {len(matches)} تطابق في {file_path}:\n\n" + '\n'.join(matches)
        else:
            return f"🔍 لم يتم العثور على أي تطابق للنمط '{pattern}' في {file_path}"

    except FileNotFoundError:
        return f"❌ الملف غير موجود: {file_path}"
    except Exception as e:
        return f"❌ خطأ في البحث: {e}"


@tool
def file_find_by_name(pattern: str, path: str = ".") -> str:
    """
    البحث عن ملفات بأسماء تطابق نمط glob.

    Args:
        pattern: نمط glob (مثل "*.py" أو "**/*.js")
        path: المسار الأساسي للبحث (افتراضي الدليل الحالي)

    Returns:
        قائمة الملفات المطابقة
    """
    try:
        full_pattern = os.path.join(path, pattern)
        matches = glob_module.glob(full_pattern, recursive=True)

        if matches:
            matches_sorted = sorted(matches)
            result = '\n'.join(matches_sorted)
            return f"📁 تم العثور على {len(matches)} ملف:\n\n{result}"
        else:
            return f"📁 لا توجد ملفات تطابق '{pattern}' في '{path}'"

    except Exception as e:
        return f"❌ خطأ في البحث عن الملفات: {e}"


# قائمة كل أدوات الملفات
FILE_TOOLS = [file_read, file_write, file_str_replace, file_find_in_content, file_find_by_name]
