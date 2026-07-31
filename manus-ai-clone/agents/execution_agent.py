"""
Execution Agent — وكيل التنفيذ
===============================
ينفذ الخطوات في الخطة باستخدام الأدوات و CodeAct.
"""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional

from .base_agent import BaseAgent
from .state import AgentState

EXECUTOR_SYSTEM_PROMPT = """أنت وكيل التنفيذ (Execution Agent) في نظام يشبه Manus AI.

مهمتك: تنفيذ الخطوة الحالية في الخطة باستخدام الأدوات المتاحة.

قواعد التنفيذ:
1. استخدم الأداة المناسبة لكل خطوة
2. إذا احتجت منطقاً معقداً، اكتب كود Python وستتم معالجته عبر CodeAct
3. بعد كل إجراء، تحقق من النتيجة قبل الانتقال
4. سجل كل ما تقوم به في سجل التنفيذ
5. إذا واجهت خطأ، حاول إصلاحه أو اطلب المساعدة

الأدوات المتاحة:
- file_read, file_write, file_str_replace, file_find_in_content, file_find_by_name
- shell_exec, shell_view, shell_wait, shell_write_to_process, shell_kill_process, shell_exec_background
- browser_navigate, browser_view, browser_click, browser_input, browser_press_key, browser_scroll, browser_screenshot, browser_console_exec, browser_get_text, browser_restart
- info_search_web, info_search_news, scrape_webpage
- expose_port, apply_deployment
- codeact_execute, codeact_install
- message_notify_user, message_ask_user

أدوات الأمن السيبراني (عند الحاجة):
- sast_scan_file, sast_scan_directory, sast_scan_snippet (فحص الثغرات في الكود)
- dependency_scan_python, dependency_scan_npm (فحص التبعيات)
- secret_scan_file, secret_scan_directory (فحص الأسرار)
- nuclei_scan (فحص ثغرات معروفة)
- nmap_scan, quick_scan, full_scan (مسح المنافذ)
- gobuster_dir, gobuster_subdomains (اكتشاف المجلدات)
- nikto_scan (فحص خادم الويب)
- sqlmap_scan (اختبار حقن SQL)
- dns_lookup, whois_lookup, get_http_headers, get_robots_txt (استكشاف)
- mobsf_scan_apk, mobsf_scan_ipa (فحص تطبيقات الهاتف)
- android_analyze_manifest, android_decompile_apk, android_extract_urls (تحليل Android)
- analyze_binary, extract_strings_binary, disassemble_function (هندسة عكسية)
- list_imports_exports, check_elf_security (تحليل ثنائيات)
- ghidra_decompile, ghidra_list_functions (تكامل Ghidra)
- ida_decompile (تكامل IDA Pro)
- frida_list_processes, frida_trace_api (تحليل ديناميكي)
- llm4decompile (فك تجميع بالذكاء الاصطناعي)

⚠️ استخدم أدوات الأمن السيبراني فقط على أنظمة لديك إذن قانوني لفحصها.

لتنفيذ كود Python، استخدم codeact_execute مع الكود المطلوب."""


class ExecutionAgent(BaseAgent):
    """
    وكيل التنفيذ
    -------------
    ينفذ الخطوة الحالية في الخطة باستخدام الأدوات.
    """

    def __init__(
        self,
        llm: Optional[Any] = None,
        tools: Optional[List[Any]] = None,
        codeact_engine=None,
    ):
        super().__init__(
            name="executor",
            llm=llm,
            tools=tools or [],
            system_prompt=EXECUTOR_SYSTEM_PROMPT,
        )
        self.codeact = codeact_engine

    def _build_tools_description(self) -> str:
        """بناء وصف الأدوات المتاحة"""
        if not self.tools:
            return "لا توجد أدوات متاحة"
        descriptions = []
        for tool in self.tools:
            if hasattr(tool, "name") and hasattr(tool, "description"):
                descriptions.append(f"- {tool.name}: {tool.description[:200]}")
        return "\n".join(descriptions)

    def _extract_tool_calls(self, response: str) -> List[Dict[str, Any]]:
        """استخراج استدعاءات الأدوات من استجابة LLM"""
        calls = []
        # نمط: ```tool_code\n{json}\n```
        json_match = re.search(r"```(?:json)?\s*(.*?)```", response, re.DOTALL)
        if json_match:
            try:
                data = json.loads(json_match.group(1))
                if isinstance(data, dict):
                    calls.append(data)
                elif isinstance(data, list):
                    calls.extend(data)
            except json.JSONDecodeError:
                pass
        return calls

    def _execute_tool(self, tool_name: str, args: Dict[str, Any]) -> str:
        """تنفيذ أداة محددة"""
        for tool in self.tools:
            if hasattr(tool, "name") and tool.name == tool_name:
                try:
                    result = tool.invoke(args)
                    return str(result)
                except Exception as e:
                    return f"خطأ في تنفيذ {tool_name}: {e}"
        return f"الأداة '{tool_name}' غير موجودة"

    def run(self, state: AgentState) -> AgentState:
        """تنفيذ الخطوة الحالية"""
        step = state.current_step
        if not step:
            state.add_error("لا توجد خطوة حالية للتنفيذ")
            return state

        self.logger.info(f"Executing step {step.get('id')}: {step.get('description')}")

        # بناء سياق التنفيذ
        tools_desc = self._build_tools_description()
        history = "\n".join(
            f"- {log['step']}: {log['tool']} → {log['result'][:200]}"
            for log in state.execution_log[-5:]
        )

        messages = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": f"""الهدف العام: {state.goal}

الخطوة الحالية: {step.get('description')}
الأدوات المتوقعة: {step.get('tools', [])}
معيار الإكمال: {step.get('criteria', '')}

الأدوات المتاحة:
{tools_desc}

آخر 5 إجراءات:
{history}

نفّذ هذه الخطوة. اكتب الأداة المطلوبة والمعطيات بصيغة JSON في كتلة ```json```."""},
        ]

        try:
            response = self._call_llm(messages)

            # استخراج وتنفيذ استدعاءات الأدوات
            tool_calls = self._extract_tool_calls(response)

            if tool_calls:
                for call in tool_calls:
                    tool_name = call.get("tool") or call.get("name", "")
                    args = call.get("args") or call.get("arguments", {})
                    result = self._execute_tool(tool_name, args)
                    state.add_execution_log(
                        step=step.get("description", ""),
                        tool=tool_name,
                        result=result,
                        success="خطأ" not in result,
                    )
                    state.add_message("executor", f"نفّذت {tool_name}: {result[:500]}")
            else:
                # إذا لم يستخرج استدعاءات، سجل الاستجابة كنص
                state.add_execution_log(
                    step=step.get("description", ""),
                    tool="llm_response",
                    result=response,
                    success=True,
                )
                state.add_message("executor", response)

            # وضع علامة على الخطوة كمكتملة
            step["status"] = "completed"
            state.current_step_index += 1
            self.logger.info(f"Step completed, moving to index {state.current_step_index}")

        except Exception as e:
            state.add_error(f"خطأ في التنفيذ: {e}")
            self.logger.error(f"Execution error: {e}")

        return state
