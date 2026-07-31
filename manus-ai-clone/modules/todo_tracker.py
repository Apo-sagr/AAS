"""
Todo Tracker — نظام تتبع المهام
================================
يدير ملف todo.md الخاص بالوكيل، ويتبع التقدم عبر الجلسة.
مبني على فلسفة Manus AI: todo.md هو مصدر الحقيقة وخريطة التنفيذ.
"""

from __future__ import annotations

import re
from datetime import datetime
from typing import List, Optional


class TodoItem:
    """عنصر مهام واحد في القائمة"""

    def __init__(
        self,
        description: str,
        completed: bool = False,
        section: str = "عام",
        id: Optional[int] = None,
    ):
        self.description = description
        self.completed = completed
        self.section = section
        self.id = id
        self.created_at = datetime.now().isoformat()
        self.completed_at: Optional[str] = None

    def mark_complete(self) -> None:
        """وضع علامة إكمال"""
        self.completed = True
        self.completed_at = datetime.now().isoformat()

    def mark_incomplete(self) -> None:
        """إزالة علامة الإكمال"""
        self.completed = False
        self.completed_at = None

    @property
    def checkbox(self) -> str:
        """عرض حالة العنصر كـ checkbox"""
        return "[x]" if self.completed else "[ ]"

    def to_markdown(self) -> str:
        """تحويل العنصر إلى سطر Markdown"""
        return f"- {self.checkbox} {self.description}"

    @classmethod
    def from_markdown(cls, line: str, section: str = "عام") -> Optional["TodoItem"]:
        """تحليل سطر Markdown إلى TodoItem"""
        line = line.strip()
        # نمط: - [x] الوصف  أو  - [ ] الوصف
        match = re.match(r"^-\s*\[([ x])\]\s*(.+)$", line, re.IGNORECASE)
        if not match:
            return None
        completed = match.group(1).lower() == "x"
        description = match.group(2).strip()
        return cls(description=description, completed=completed, section=section)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "description": self.description,
            "completed": self.completed,
            "section": self.section,
            "created_at": self.created_at,
            "completed_at": self.completed_at,
        }


class TodoTracker:
    """
    نظام تتبع المهام
    -----------------
    يقرأ ويكتب ملف todo.md ويوفر واجهة برمجية لإدارة المهام.
    """

    def __init__(self, file_path: str = "todo.md"):
        self.file_path = file_path
        self.sections: dict[str, List[TodoItem]] = {}
        self.load()

    def load(self) -> None:
        """قراءة ملف todo.md وتحليله"""
        self.sections.clear()
        try:
            with open(self.file_path, "r", encoding="utf-8") as f:
                lines = f.readlines()
        except FileNotFoundError:
            self.sections["عام"] = []
            return

        current_section = "عام"
        for line in lines:
            stripped = line.strip()
            # عنوان قسم: ## العنوان
            if stripped.startswith("## "):
                current_section = stripped[3:].strip()
                self.sections[current_section] = []
            # عنصر مهام: - [x]/[ ] ...
            elif stripped.startswith("- ["):
                item = TodoItem.from_markdown(stripped, current_section)
                if item:
                    item.id = len(self.sections.get(current_section, []))
                    self.sections.setdefault(current_section, []).append(item)

    def save(self) -> None:
        """كتابة القائمة إلى ملف todo.md"""
        lines = []
        for section, items in self.sections.items():
            lines.append(f"## {section}\n")
            for item in items:
                lines.append(item.to_markdown() + "\n")
            lines.append("\n")

        with open(self.file_path, "w", encoding="utf-8") as f:
            f.writelines(lines)

    def add_task(self, description: str, section: str = "عام") -> TodoItem:
        """إضافة مهمة جديدة"""
        items = self.sections.setdefault(section, [])
        item = TodoItem(
            description=description,
            section=section,
            id=len(items),
        )
        items.append(item)
        self.save()
        return item

    def complete_task(self, section: str, task_index: int) -> bool:
        """وضع علامة إكمال على مهمة"""
        items = self.sections.get(section, [])
        if 0 <= task_index < len(items):
            items[task_index].mark_complete()
            self.save()
            return True
        return False

    def uncomplete_task(self, section: str, task_index: int) -> bool:
        """إزالة علامة الإكمال"""
        items = self.sections.get(section, [])
        if 0 <= task_index < len(items):
            items[task_index].mark_incomplete()
            self.save()
            return True
        return False

    def get_progress(self) -> dict:
        """حساب نسبة التقدم"""
        total = 0
        completed = 0
        for items in self.sections.values():
            total += len(items)
            completed += sum(1 for i in items if i.completed)
        return {
            "total": total,
            "completed": completed,
            "remaining": total - completed,
            "percentage": round(completed / total * 100, 1) if total else 0,
        }

    def get_next_incomplete(self) -> Optional[TodoItem]:
        """الحصول على أول مهمة غير مكتملة"""
        for section, items in self.sections.items():
            for item in items:
                if not item.completed:
                    return item
        return None

    def get_section_summary(self, section: str) -> str:
        """ملخص قسم معين"""
        items = self.sections.get(section, [])
        if not items:
            return f"لا توجد مهام في القسم '{section}'"
        total = len(items)
        done = sum(1 for i in items if i.completed)
        return f"{section}: {done}/{total} مكتمل"

    def __str__(self) -> str:
        progress = self.get_progress()
        return (
            f"TodoTracker ({progress['completed']}/{progress['total']} = "
            f"{progress['percentage']}%)\n"
            f"الملف: {self.file_path}"
        )
