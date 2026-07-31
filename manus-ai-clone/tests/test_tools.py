"""
اختبارات الأدوات (Tools Tests)
==============================
يختبر كل مجموعة أدوات بشكل مستقل.
"""

import os
import tempfile
import pytest


# ──────────────────────────────────────────────
# اختبارات أدوات الملفات
# ──────────────────────────────────────────────

class TestFileTools:
    def test_file_write_and_read(self):
        from tools.file_tools import file_write, file_read

        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
            path = f.name

        try:
            file_write.invoke({"file_path": path, "content": "Hello World"})
            content = file_read.invoke({"file_path": path})
            assert "Hello World" in content
        finally:
            os.unlink(path)

    def test_file_str_replace(self):
        from tools.file_tools import file_write, file_str_replace, file_read

        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
            path = f.name

        try:
            file_write.invoke({"file_path": path, "content": "hello world"})
            file_str_replace.invoke({"file_path": path, "old_str": "hello", "new_str": "Hi"})
            content = file_read.invoke({"file_path": path})
            assert "Hi world" in content
        finally:
            os.unlink(path)

    def test_file_find_in_content(self):
        from tools.file_tools import file_write, file_find_in_content

        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
            path = f.name

        try:
            file_write.invoke({"file_path": path, "content": "line1\nline2\nline3"})
            result = file_find_in_content.invoke({"file_path": path, "pattern": "line2"})
            assert "line2" in result
        finally:
            os.unlink(path)


# ──────────────────────────────────────────────
# اختبارات أدوات Shell
# ──────────────────────────────────────────────

class TestShellTools:
    def test_shell_exec(self):
        from tools.shell_tools import shell_exec
        result = shell_exec.invoke({"command": "echo 'hello test'"})
        assert "hello test" in result

    def test_shell_exec_with_error(self):
        from tools.shell_tools import shell_exec
        result = shell_exec.invoke({"command": "nonexistent_command_12345"})
        # يجب أن يعيد خطأ
        assert isinstance(result, str)


# ──────────────────────────────────────────────
# اختبارات أدوات البحث
# ──────────────────────────────────────────────

class TestSearchTools:
    def test_info_search_web(self):
        from tools.search_tools import info_search_web
        result = info_search.invoke({"query": "Python programming", "max_results": 3})
        assert isinstance(result, str)
        assert len(result) > 0


# ──────────────────────────────────────────────
# اختبارات CodeAct
# ──────────────────────────────────────────────

class TestCodeAct:
    def test_simple_execution(self):
        from modules.codeact import CodeActEngine
        engine = CodeActEngine()
        result = engine.execute("x = 2 + 3\nprint(x)")
        assert result.success
        assert "5" in result.stdout

    def test_error_handling(self):
        from modules.codeact import CodeActEngine
        engine = CodeActEngine()
        result = engine.execute("1/0")
        assert not result.success
        assert result.error is not None

    def test_state_persistence(self):
        from modules.codeact import CodeActEngine
        engine = CodeActEngine()
        engine.execute("x = 42")
        result = engine.execute("print(x)")
        assert "42" in result.stdout

    def test_dangerous_code_blocked(self):
        from modules.codeact import CodeActEngine
        engine = CodeActEngine()
        result = engine.execute("exec('print(1)')")
        assert not result.success


# ──────────────────────────────────────────────
# اختبارات Todo Tracker
# ──────────────────────────────────────────────

class TestTodoTracker:
    def test_add_and_complete(self):
        from modules.todo_tracker import TodoTracker
        with tempfile.NamedTemporaryFile(mode="w", suffix=".md", delete=False) as f:
            path = f.name
        try:
            tracker = TodoTracker(path)
            tracker.add_task("اختبار المهمة", "تجارب")
            assert len(tracker.sections["تجارب"]) == 1
            tracker.complete_task("تجارب", 0)
            assert tracker.sections["تجارب"][0].completed
        finally:
            os.unlink(path)

    def test_progress(self):
        from modules.todo_tracker import TodoTracker
        with tempfile.NamedTemporaryFile(mode="w", suffix=".md", delete=False) as f:
            path = f.name
        try:
            tracker = TodoTracker(path)
            tracker.add_task("مهمة 1", "تجارب")
            tracker.add_task("مهمة 2", "تجارب")
            tracker.complete_task("تجارب", 0)
            progress = tracker.get_progress()
            assert progress["total"] == 2
            assert progress["completed"] == 1
            assert progress["percentage"] == 50.0
        finally:
            os.unlink(path)


# ──────────────────────────────────────────────
# اختبارات الذاكرة
# ──────────────────────────────────────────────

class TestMemory:
    def test_short_term_memory(self):
        from modules.memory import ShortTermMemory
        mem = ShortTermMemory("test-session")
        mem.add_message("user", "مرحبا")
        mem.add_message("assistant", "أهلاً")
        messages = mem.get_messages()
        assert len(messages) == 2
        assert messages[0]["role"] == "user"
        mem.close()

    def test_context(self):
        from modules.memory import ShortTermMemory
        mem = ShortTermMemory("test-session")
        mem.set_context("key1", "value1")
        assert mem.get_context("key1") == "value1"
        mem.close()


# ──────────────────────────────────────────────
# اختبارات حالة الوكيل
# ──────────────────────────────────────────────

class TestAgentState:
    def test_state_creation(self):
        from agents.state import AgentState
        state = AgentState(goal="اختبار")
        assert state.goal == "اختبار"
        assert state.plan == []
        assert not state.is_complete

    def test_add_message(self):
        from agents.state import AgentState
        state = AgentState(goal="اختبار")
        state.add_message("user", "مرحبا")
        assert len(state.messages) == 1
        assert state.messages[0]["content"] == "مرحبا"

    def test_progress(self):
        from agents.state import AgentState
        state = AgentState(goal="اختبار")
        state.plan = [
            {"status": "completed"},
            {"status": "pending"},
            {"status": "completed"},
        ]
        assert state.progress_percentage == 66.7
