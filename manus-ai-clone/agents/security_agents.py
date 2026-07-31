# ============================================================
# agents/security_agents.py — وكلاء الأمن المتخصصين
# ============================================================
"""
وكلاء الأمن السيبراني المتخصصون لوكيل Manus AI Clone.

هؤلاء الوكلاء متخصصون في مهام الأمن السيبراني:
- SecurityPentestAgent: وكيل اختبار الاختراق (Penetration Testing)
- SecurityAuditAgent: وكيل تدقيق الكود وتحليل الثغرات (SAST/Audit)
- SecurityReversingAgent: وكيل الهندسة العكسية وتحليل الثنائيات
- MobileSecurityAgent: وكيل فحص تطبيقات الهاتف

يمكن دمجهم في coordinator.py كأفرع متخصصة أو استخدامهم بشكل مستقل.

الاستخدام:
    from agents.security_agents import SecurityPentestAgent
    agent = SecurityPentestAgent()
    result = agent.run(state)
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from .base_agent import BaseAgent
from .state import AgentState

logger = logging.getLogger(__name__)


# ============================================================
# وكيل اختبار الاختراق
# ============================================================

class SecurityPentestAgent(BaseAgent):
    """
    وكيل اختبار الاختراق (Penetration Testing Agent)
    -----------------------------------------------
    متخصص في:
    - استكشاف الشبكات والأنظمة (Reconnaissance)
    - مسح المنافذ والخدمات (Port Scanning)
    - اكتشاف الثغرات (Vulnerability Discovery)
    - اختبار حقن SQL و XSS
    - استكشاف المجلدات المخفية
    """

    PENTEST_SYSTEM_PROMPT = """أنت وكيل اختبار اختراق (Penetration Testing) متخصص.

مهمتك:
1. استكشاف الهدف (reconnaissance) — جمع المعلومات الأولية
2. مسح المنافذ والخدمات باستخدام nmap
3. اكتشاف المجلدات والنطاقات الفرعية باستخدام gobuster
4. فحص ثغرات خادم الويب باستخدام nikto
5. اختبار حقن SQL باستخدام sqlmap
6. فحص الثغرات المعروفة باستخدام nuclei

⚠️ مهم: استخدم هذه الأدوات فقط على أنظمة لديك إذن قانوني لفحصها.

أدوات المتاحة:
- nmap_scan: مسح المنافذ
- quick_scan: مسح سريع
- gobuster_dir: اكتشاف المجلدات
- nikto_scan: فحص خادم الويب
- sqlmap_scan: اختبار حقن SQL
- dns_lookup: استعلام DNS
- whois_lookup: معلومات النطاق
- get_http_headers: رؤوس HTTP

خطوات العمل:
1. ابدأ بـ reconnaissance (DNS, WHOIS, HTTP headers)
2. قم بمسح المنافذ السريع
3. بناءً على النتائج، استهدف الخدمات المكتشفة
4. وثّق كل النتائج في تقرير منظم"""

    def __init__(self, llm: Optional[Any] = None):
        from tools.pentest_tools import PENTEST_TOOLS
        super().__init__(
            name="security_pentest",
            llm=llm,
            tools=PENTEST_TOOLS,
            system_prompt=self.PENTEST_SYSTEM_PROMPT,
        )

    def run(self, state: AgentState) -> AgentState:
        """تنفيذ مهمة اختبار اختراق."""
        from tools.pentest_tools import execute_pentest_tool, get_all_recon_info

        self.logger.info(f"Pentest agent starting: {state.goal}")

        # إذا كان الهدف استكشاف هدف محدد
        target = state.context.get("target", "") if state.context else ""

        if target:
            # جمع معلومات reconnaissance
            recon_result = get_all_recon_info(target)
            state.execution_log.append({
                "agent": "security_pentest",
                "action": "reconnaissance",
                "target": target,
                "result": recon_result,
                "status": "completed",
            })

            # استخدام LLM لتحليل النتائج وتحديد الخطوات التالية
            if self.llm:
                messages = [
                    {"role": "system", "content": self.system_prompt},
                    {"role": "user", "content": (
                        f"الهدف: {target}\n"
                        f"نتائج الاستكشاف: {recon_result}\n\n"
                        f"بناءً على هذه النتائج، ما الخطوات التالية لاختبار الاختراق؟ "
                        f"حدد الأدوات والمعلمات المناسبة."
                    )},
                ]
                analysis = self._call_llm(messages)
                state.execution_log.append({
                    "agent": "security_pentest",
                    "action": "analysis",
                    "result": analysis,
                    "status": "completed",
                })

        state.context = state.context or {}
        state.context["pentest_completed"] = True
        return state


# ============================================================
# وكيل تدقيق الكود وتحليل الثغرات
# ============================================================

class SecurityAuditAgent(BaseAgent):
    """
    وكيل تدقيق الكود (SAST/Audit Agent)
    -----------------------------------
    متخصص في:
    - التحليل الثابت للكود (SAST)
    - فحص الثغرات في الكود المصدري
    - فحص التبعيات (Dependency Scanning)
    - فحص الأسرار (Secret Scanning)
    - فحص ملفات ML للأمان
    """

    AUDIT_SYSTEM_PROMPT = """أنت وكيل تدقيق أمني للكود (Security Audit / SAST) متخصص.

مهمتك:
1. فحص الكود المصدري للثغرات الأمنية
2. تحديد أنماط الثغرات: SQL Injection, XSS, Command Injection, Path Traversal,
   Hardcoded Secrets, Insecure Deserialization, Weak Crypto, SSRF
3. ربط كل ثغرة بـ CWE/OWASP المناسب
4. تقييم مستوى الخطورة (Critical, High, Medium, Low)
5. تقديم توصيات للمعالجة (Remediation)
6. فحص التبعيات للثغرات المعروفة
7. فحص الأسرار المدمجة (API keys, passwords, tokens)

الأدوات المتاحة:
- sast_scan_file: فحص ملف واحد
- sast_scan_directory: فحص مجلد كامل
- sast_scan_snippet: فحص مقطع كود
- dependency_scan_python: فحص requirements.txt
- dependency_scan_npm: فحص package.json
- secret_scan_file: فحص ملف للأسرار
- secret_scan_directory: فحص مجلد للأسرار
- nuclei_scan: فحص ثغرات معروفة في URL

أخرج النتائج بصيغة منظمة مع:
- نوع الثغرة (Vulnerability Type)
- مستوى الخطورة (Severity)
- الملف والسطر (File:Line)
- الوصف (Description)
- المعالجة المقترحة (Remediation)
- معرف CWE/OWASP"""

    def __init__(self, llm: Optional[Any] = None):
        from tools.security_tools import SECURITY_TOOLS
        super().__init__(
            name="security_audit",
            llm=llm,
            tools=SECURITY_TOOLS,
            system_prompt=self.AUDIT_SYSTEM_PROMPT,
        )

    def run(self, state: AgentState) -> AgentState:
        """تنفيذ تدقيق أمني للكود."""
        from tools.security_tools import (
            execute_security_tool,
            format_vulnerability_report,
        )

        self.logger.info(f"Security audit agent starting: {state.goal}")

        target_path = state.context.get("target_path", "") if state.context else ""

        if target_path:
            # فحص الثغرات
            import os
            if os.path.isdir(target_path):
                scan_result = execute_security_tool("sast_scan_directory", file_path=target_path)
            else:
                scan_result = execute_security_tool("sast_scan_file", file_path=target_path)

            state.execution_log.append({
                "agent": "security_audit",
                "action": "sast_scan",
                "target": target_path,
                "result": scan_result,
                "status": "completed",
            })

            # فحص الأسرار
            if os.path.isdir(target_path):
                secret_result = execute_security_tool("secret_scan_directory", directory_path=target_path)
            else:
                secret_result = execute_security_tool("secret_scan_file", file_path=target_path)

            state.execution_log.append({
                "agent": "security_audit",
                "action": "secret_scan",
                "target": target_path,
                "result": secret_result,
                "status": "completed",
            })

            # تحليل النتائج باستخدام LLM
            if self.llm:
                messages = [
                    {"role": "system", "content": self.system_prompt},
                    {"role": "user", "content": (
                        f"نتائج فحص الثغرات:\n{scan_result}\n\n"
                        f"نتائج فحص الأسرار:\n{secret_result}\n\n"
                        f"حلل هذه النتائج وقدّم تقريراً أمنياً مفصلاً مع توصيات المعالجة."
                    )},
                ]
                analysis = self._call_llm(messages)
                state.execution_log.append({
                    "agent": "security_audit",
                    "action": "analysis",
                    "result": analysis,
                    "status": "completed",
                })

        state.context = state.context or {}
        state.context["audit_completed"] = True
        return state


# ============================================================
# وكيل الهندسة العكسية
# ============================================================

class SecurityReversingAgent(BaseAgent):
    """
    وكيل الهندسة العكسية (Reverse Engineering Agent)
    -----------------------------------------------
    متخصص في:
    - تحليل الملفات الثنائية (ELF, PE)
    - فك التجميع (Disassembly)
    - استخراج النصوص والمعلومات
    - فحص ميزات الحماية (NX, PIE, RELRO, Canary)
    - التكامل مع GhidraMCP و IDA Pro MCP
    - التكامل مع Frida للتحليل الديناميكي
    """

    REVERSING_SYSTEM_PROMPT = """أنت وكيل هندسة عكسية (Reverse Engineering) متخصص.

مهمتك:
1. تحليل الملفات الثنائية (ELF, PE)
2. استخراج المعلومات: المعمارية، الأقسام، نقطة الدخول
3. استخراج النصوص المثيرة للاهتمام (URLs, IPs, مفاتيح API, أوامر مشبوهة)
4. فحص ميزات الحماية (NX, PIE, RELRO, Stack Canary, FORTIFY)
5. فك التجميع للدوال المهمة
6. استخراج الدوال المستوردة والمصدرة

الأدوات المتاحة:
- analyze_binary: تحليل ملف ثنائي
- extract_strings_binary: استخراج النصوص
- disassemble_function: فك تجميع دالة
- list_imports_exports: الدوال المستوردة/المصدرة
- check_elf_security: فحص ميزات الحماية
- ghidra_decompile: فك تجميع عبر GhidraMCP
- ghidra_list_functions: قائمة الدوال في Ghidra
- ida_decompile: فك تجميع عبر IDA Pro MCP
- frida_list_processes: قائمة العمليات (Frida)
- frida_trace_api: تتبع API calls
- llm4decompile: فك تجميع بالذكاء الاصطناعي

خطوات العمل:
1. تحليل الملف الثنائي (analyze_binary)
2. فحص ميزات الحماية (check_elf_security)
3. استخراج النصوص (extract_strings_binary)
4. استخراج الدوال المستوردة/المصدرة (list_imports_exports)
5. فك تجميع الدوال المهمة (disassemble_function)
6. تحليل النتائج وتقديم تقرير"""

    def __init__(self, llm: Optional[Any] = None):
        from tools.reversing_tools import REVERSING_TOOLS
        super().__init__(
            name="security_reversing",
            llm=llm,
            tools=REVERSING_TOOLS,
            system_prompt=self.REVERSING_SYSTEM_PROMPT,
        )

    def run(self, state: AgentState) -> AgentState:
        """تنفيذ مهمة هندسة عكسية."""
        from tools.reversing_tools import execute_reversing_tool

        self.logger.info(f"Reversing agent starting: {state.goal}")

        target_binary = state.context.get("target_binary", "") if state.context else ""

        if target_binary:
            # تحليل الملف الثنائي
            info = execute_reversing_tool("analyze_binary", file_path=target_binary)
            state.execution_log.append({
                "agent": "security_reversing",
                "action": "analyze_binary",
                "result": info,
                "status": "completed",
            })

            # فحص ميزات الحماية
            security = execute_reversing_tool("check_elf_security", file_path=target_binary)
            state.execution_log.append({
                "agent": "security_reversing",
                "action": "check_elf_security",
                "result": security,
                "status": "completed",
            })

            # استخراج النصوص
            strings = execute_reversing_tool("extract_strings_binary", file_path=target_binary)
            state.execution_log.append({
                "agent": "security_reversing",
                "action": "extract_strings",
                "result": strings,
                "status": "completed",
            })

            # استخراج الدوال المستوردة/المصدرة
            imports_exports = execute_reversing_tool("list_imports_exports", file_path=target_binary)
            state.execution_log.append({
                "agent": "security_reversing",
                "action": "list_imports_exports",
                "result": imports_exports,
                "status": "completed",
            })

            # تحليل النتائج باستخدام LLM
            if self.llm:
                messages = [
                    {"role": "system", "content": self.system_prompt},
                    {"role": "user", "content": (
                        f"تحليل الملف الثنائي:\n{info}\n\n"
                        f"ميزات الحماية:\n{security}\n\n"
                        f"النصوص المثيرة:\n{strings}\n\n"
                        f"الدوال المستوردة/المصدرة:\n{imports_exports}\n\n"
                        f"حلل هذا الملف الثنائي وقدّم تقييماً أمنياً."
                    )},
                ]
                analysis = self._call_llm(messages)
                state.execution_log.append({
                    "agent": "security_reversing",
                    "action": "analysis",
                    "result": analysis,
                    "status": "completed",
                })

        state.context = state.context or {}
        state.context["reversing_completed"] = True
        return state


# ============================================================
# وكيل فحص تطبيقات الهاتف
# ============================================================

class MobileSecurityAgent(BaseAgent):
    """
    وكيل فحص أمن تطبيقات الهاتف (Mobile Security Agent)
    --------------------------------------------------
    متخصص في:
    - فحص تطبيقات Android (APK)
    - فحص تطبيقات iOS (IPA)
    - تحليل AndroidManifest.xml والأذونات
    - فك تجميع APK
    - استخراج URLs ومفاتيح API من التطبيقات
    - التكامل مع MobSF (Mobile Security Framework)
    """

    MOBILE_SYSTEM_PROMPT = """أنت وكيل فحص أمن تطبيقات الهاتف (Mobile Security) متخصص.

مهمتك:
1. فحص تطبيقات Android (APK) — تحليل Manifest، الأذونات، فك التجميع
2. فحص تطبيقات iOS (IPA) — عبر MobSF
3. تحليل الأذونات الخطرة وتقييم مخاطرها
4. استخراج URLs ومفاتيح API من التطبيقات
5. فك تجميع الكود (jadx/apktool)
6. التكامل مع MobSF REST API للفحص الشامل

الأدوات المتاحة:
- mobsf_scan_apk: فحص APK عبر MobSF
- mobsf_scan_ipa: فحص IPA عبر MobSF
- android_analyze_manifest: تحليل AndroidManifest.xml
- android_decompile_apk: فك تجميع APK
- android_extract_urls: استخراج URLs ومفاتيح API
- android_analyze_apk: تحليل شامل للـ APK

⚠️ استخدم MobSF (Docker) للفحص الشامل:
    docker run -it -p 8000:8000 opensecurity/mobile-security-framework-mobsf

خطوات العمل:
1. تحليل Manifest والأذونات (android_analyze_manifest)
2. استخراج URLs ومفاتيح API (android_extract_urls)
3. فك تجميع APK (android_decompile_apk)
4. فحص شامل عبر MobSF (mobsf_scan_apk) — إذا كان MobSF متاحاً
5. تحليل النتائج وتقديم تقرير أمني"""

    def __init__(self, llm: Optional[Any] = None):
        from tools.mobile_security_tools import MOBILE_SECURITY_TOOLS
        super().__init__(
            name="mobile_security",
            llm=llm,
            tools=MOBILE_SECURITY_TOOLS,
            system_prompt=self.MOBILE_SYSTEM_PROMPT,
        )

    def run(self, state: AgentState) -> AgentState:
        """
        تنفيذ فحص أمني شامل لتطبيق هاتف عبر Pipeline كامل من 4 مراحل.

        المراحل:
        1. فهم بنية التطبيق (Architecture Analysis) — تحليل Manifest، فك التجميع، استخراج URLs
        2. تتبع مصادر البيانات (Data Source Tracing) — استخراج الأسرار (APKLeaks)، فحص المكونات المعتمدة (SCA)
        3. تحليل الاتصالات الخارجية (External Connections) — تحليل حركة الشبكة (PCAP/mitmproxy)، اختبار ديناميكي (Drozer)
        4. العثور على الثغرات وتأكيدها (Vulnerability Discovery & Confirmation) — Frida, API fuzzing, تصفية الإيجابيات الخاطئة
        """
        from tools.mobile_security_tools import execute_mobile_security_tool
        from tools.api_security_tools import execute_api_security_tool
        import json as _json

        self.logger.info(f"Mobile security agent starting pipeline: {state.goal}")

        apk_path = state.context.get("apk_path", "") if state.context else ""
        package_name = state.context.get("package_name", "") if state.context else ""
        pcap_path = state.context.get("pcap_path", "") if state.context else ""
        api_endpoints = state.context.get("api_endpoints", []) if state.context else []
        auth_token = state.context.get("auth_token", "") if state.context else ""

        pipeline_results = {
            "stages": {},
            "vulnerabilities": [],
            "secrets_found": [],
            "api_issues": [],
        }

        # ================================================================
        # المرحلة 1: فهم بنية التطبيق (Architecture Analysis)
        # ================================================================
        self.logger.info("Pipeline Stage 1: Architecture Analysis")
        stage1 = {"name": "architecture_analysis", "tools": []}

        if apk_path:
            # 1a. تحليل Manifest
            manifest_result = execute_mobile_security_tool("android_analyze_manifest", apk_path=apk_path)
            stage1["tools"].append({"tool": "android_analyze_manifest", "result": manifest_result})
            state.execution_log.append({
                "agent": "mobile_security",
                "stage": 1,
                "action": "android_analyze_manifest",
                "target": apk_path,
                "result": manifest_result,
                "status": "completed",
            })

            # 1b. استخراج URLs ونقاط API
            urls_result = execute_mobile_security_tool("android_extract_urls", apk_path=apk_path)
            stage1["tools"].append({"tool": "android_extract_urls", "result": urls_result})
            state.execution_log.append({
                "agent": "mobile_security",
                "stage": 1,
                "action": "android_extract_urls",
                "target": apk_path,
                "result": urls_result,
                "status": "completed",
            })

            # تخزين URLs المكتشفة للاستخدام في المراحل اللاحقة
            if urls_result.get("success") and "result" in urls_result:
                extracted_urls = urls_result["result"].get("urls", [])
                if extracted_urls:
                    state.context["discovered_urls"] = extracted_urls
                    for url in extracted_urls:
                        if url not in api_endpoints:
                            api_endpoints.append({"url": url, "method": "GET"})

            # 1c. فك التجميع
            decompile_result = execute_mobile_security_tool("android_decompile", apk_path=apk_path)
            stage1["tools"].append({"tool": "android_decompile", "result": decompile_result})
            state.execution_log.append({
                "agent": "mobile_security",
                "stage": 1,
                "action": "android_decompile",
                "target": apk_path,
                "result": decompile_result,
                "status": "completed",
            })

            # 1d. فحص MobSF الشامل (إذا كان متاحاً)
            mobsf_result = execute_mobile_security_tool("mobsf_scan_apk", apk_path=apk_path)
            stage1["tools"].append({"tool": "mobsf_scan_apk", "result": mobsf_result})
            state.execution_log.append({
                "agent": "mobile_security",
                "stage": 1,
                "action": "mobsf_scan",
                "target": apk_path,
                "result": mobsf_result,
                "status": "completed",
            })

            # استخراج اسم الحزمة من نتائج Manifest إذا لم يكن متوفراً
            if not package_name:
                manifest_data = manifest_result.get("result", {})
                if isinstance(manifest_data, dict):
                    package_name = manifest_data.get("package_name", "")

        stage1["status"] = "completed"
        pipeline_results["stages"]["stage_1"] = stage1

        # ================================================================
        # المرحلة 2: تتبع مصادر البيانات (Data Source Tracing)
        # ================================================================
        self.logger.info("Pipeline Stage 2: Data Source Tracing (Secrets + SCA)")
        stage2 = {"name": "data_source_tracing", "tools": []}

        if apk_path:
            # 2a. استخراج الأسرار (APKLeaks)
            apkleaks_result = execute_mobile_security_tool("apkleaks_scan", apk_path=apk_path)
            stage2["tools"].append({"tool": "apkleaks_scan", "result": apkleaks_result})
            state.execution_log.append({
                "agent": "mobile_security",
                "stage": 2,
                "action": "apkleaks_scan",
                "target": apk_path,
                "result": apkleaks_result,
                "status": "completed",
            })

            # تخزين الأسرار المكتشفة
            if apkleaks_result.get("success") and "result" in apkleaks_result:
                secrets = apkleaks_result["result"].get("findings", [])
                if secrets:
                    pipeline_results["secrets_found"] = secrets
                    state.context["secrets_found"] = secrets

            # 2b. فحص المكونات المعتمدة (SCA)
            sca_result = execute_mobile_security_tool("sca_scan", target_path=apk_path)
            stage2["tools"].append({"tool": "sca_scan", "result": sca_result})
            state.execution_log.append({
                "agent": "mobile_security",
                "stage": 2,
                "action": "sca_scan",
                "target": apk_path,
                "result": sca_result,
                "status": "completed",
            })

        stage2["status"] = "completed"
        pipeline_results["stages"]["stage_2"] = stage2

        # ================================================================
        # المرحلة 3: تحليل الاتصالات الخارجية (External Connections)
        # ================================================================
        self.logger.info("Pipeline Stage 3: External Connections Analysis")
        stage3 = {"name": "external_connections", "tools": []}

        # 3a. تحليل حركة الشبكة (PCAP) — إذا كان ملف PCAP متوفراً
        if pcap_path:
            traffic_result = execute_mobile_security_tool("network_traffic_analyze", pcap_path=pcap_path)
            stage3["tools"].append({"tool": "network_traffic_analyze", "result": traffic_result})
            state.execution_log.append({
                "agent": "mobile_security",
                "stage": 3,
                "action": "network_traffic_analyze",
                "target": pcap_path,
                "result": traffic_result,
                "status": "completed",
            })

            # إضافة نقاط API المكتشفة من حركة الشبكة
            if traffic_result.get("success") and "result" in traffic_result:
                traffic_data = traffic_result["result"]
                discovered_api_endpoints = traffic_data.get("api_endpoints", [])
                for endpoint in discovered_api_endpoints:
                    if endpoint not in api_endpoints:
                        api_endpoints.append(endpoint)
                state.context["network_analysis"] = traffic_data

        # 3b. الاختبار الديناميكي (Drozer) — إذا كان اسم الحزمة متوفراً
        if package_name:
            drozer_result = execute_mobile_security_tool("drozer_scan", package_name=package_name)
            stage3["tools"].append({"tool": "drozer_scan", "result": drozer_result})
            state.execution_log.append({
                "agent": "mobile_security",
                "stage": 3,
                "action": "drozer_scan",
                "target": package_name,
                "result": drozer_result,
                "status": "completed",
            })

            # استخراج الثغرات من نتائج Drozer
            if drozer_result.get("success") and "result" in drozer_result:
                drozer_vulns = drozer_result["result"].get("vulnerabilities", [])
                pipeline_results["vulnerabilities"].extend(drozer_vulns)

            # 3c. تجاوز SSL Pinning (Frida) — لتسهيل التقاط حركة الشبكة
            frida_ssl_result = execute_mobile_security_tool("frida_bypass_ssl", package_name=package_name)
            stage3["tools"].append({"tool": "frida_bypass_ssl", "result": frida_ssl_result})
            state.execution_log.append({
                "agent": "mobile_security",
                "stage": 3,
                "action": "frida_bypass_ssl",
                "target": package_name,
                "result": frida_ssl_result,
                "status": "completed",
            })

        stage3["status"] = "completed"
        pipeline_results["stages"]["stage_3"] = stage3

        # ================================================================
        # المرحلة 4: العثور على الثغرات وتأكيدها (Vulnerability Discovery)
        # ================================================================
        self.logger.info("Pipeline Stage 4: Vulnerability Discovery & Confirmation")
        stage4 = {"name": "vulnerability_discovery", "tools": []}

        # 4a. فحص نقاط API المكتشفة باستخدام ZAP
        if api_endpoints:
            base_urls = set()
            for ep in api_endpoints:
                url = ep.get("url", "") if isinstance(ep, dict) else ep
                if url:
                    try:
                        from urllib.parse import urlparse
                        parsed = urlparse(url)
                        base_urls.add(f"{parsed.scheme}://{parsed.netloc}")
                    except Exception:
                        pass

            for base_url in base_urls:
                zap_result = execute_api_security_tool("zap_scan_api", target_url=base_url)
                stage4["tools"].append({"tool": "zap_scan_api", "result": zap_result})
                state.execution_log.append({
                    "agent": "mobile_security",
                    "stage": 4,
                    "action": "zap_scan_api",
                    "target": base_url,
                    "result": zap_result,
                    "status": "completed",
                })

                if zap_result.get("success") and "result" in zap_result:
                    zap_data = zap_result["result"]
                    zap_alerts = zap_data.get("stages", {}).get("alerts", {}).get("alerts", [])
                    for alert in zap_alerts:
                        pipeline_results["api_issues"].append({
                            "source": "ZAP",
                            "alert": alert.get("alert", ""),
                            "risk": alert.get("risk", ""),
                            "url": alert.get("url", ""),
                            "description": alert.get("description", ""),
                        })

        # 4b. اختبار حقن SQL في نقاط API (SQLMap)
        if api_endpoints:
            sqlmap_result = execute_api_security_tool(
                "sqlmap_test_endpoints",
                endpoints=api_endpoints,
                auth_token=auth_token if auth_token else None,
            )
            stage4["tools"].append({"tool": "sqlmap_test_endpoints", "result": sqlmap_result})
            state.execution_log.append({
                "agent": "mobile_security",
                "stage": 4,
                "action": "sqlmap_test_endpoints",
                "result": sqlmap_result,
                "status": "completed",
            })

            if sqlmap_result.get("success") and "result" in sqlmap_result:
                sqlmap_data = sqlmap_result["result"]
                for vuln_ep in sqlmap_data.get("vulnerable_endpoints", []):
                    pipeline_results["api_issues"].append({
                        "source": "SQLMap",
                        "type": "SQL Injection",
                        "url": vuln_ep.get("url", ""),
                        "injection_points": vuln_ep.get("injection_points", []),
                    })

        # 4c. اختبار تجاوز المصادقة في نقاط API
        for ep in api_endpoints[:5]:
            url = ep.get("url", "") if isinstance(ep, dict) else ep
            if url:
                auth_bypass_result = execute_api_security_tool("api_test_auth_bypass", url=url)
                stage4["tools"].append({"tool": "api_test_auth_bypass", "result": auth_bypass_result})
                state.execution_log.append({
                    "agent": "mobile_security",
                    "stage": 4,
                    "action": "api_test_auth_bypass",
                    "target": url,
                    "result": auth_bypass_result,
                    "status": "completed",
                })

                if auth_bypass_result.get("success") and "result" in auth_bypass_result:
                    if auth_bypass_result["result"].get("auth_bypass_detected"):
                        pipeline_results["api_issues"].append({
                            "source": "APIFuzzer",
                            "type": "Authentication Bypass",
                            "url": url,
                        })

        # 4d. تجاوز كشف الجذر (Frida)
        if package_name:
            frida_root_result = execute_mobile_security_tool("frida_bypass_root", package_name=package_name)
            stage4["tools"].append({"tool": "frida_bypass_root", "result": frida_root_result})
            state.execution_log.append({
                "agent": "mobile_security",
                "stage": 4,
                "action": "frida_bypass_root",
                "target": package_name,
                "result": frida_root_result,
                "status": "completed",
            })

            # 4e. استخراج التوكنات (Frida)
            frida_tokens_result = execute_mobile_security_tool("frida_extract_tokens", package_name=package_name)
            stage4["tools"].append({"tool": "frida_extract_tokens", "result": frida_tokens_result})
            state.execution_log.append({
                "agent": "mobile_security",
                "stage": 4,
                "action": "frida_extract_tokens",
                "target": package_name,
                "result": frida_tokens_result,
                "status": "completed",
            })

        stage4["status"] = "completed"
        pipeline_results["stages"]["stage_4"] = stage4

        # ================================================================
        # تصفية الإيجابيات الخاطئة (False Positive Filtering)
        # ================================================================
        self.logger.info("Pipeline: Filtering false positives")
        pipeline_results["filtered_vulnerabilities"] = self._filter_false_positives(
            pipeline_results["vulnerabilities"],
            pipeline_results["api_issues"],
        )

        # ================================================================
        # توليد التقرير النهائي عبر LLM
        # ================================================================
        if self.llm:
            self.logger.info("Pipeline: Generating final report via LLM")
            final_report = self._generate_final_report(pipeline_results, state)
            state.execution_log.append({
                "agent": "mobile_security",
                "action": "final_report",
                "result": final_report,
                "status": "completed",
            })
            state.final_answer = final_report
        else:
            state.final_answer = self._format_pipeline_summary(pipeline_results)

        state.context = state.context or {}
        state.context["mobile_scan_completed"] = True
        state.context["pipeline_results"] = pipeline_results
        return state

    def _filter_false_positives(self, vulnerabilities, api_issues):
        """
        يصفّي الإيجابيات الخاطئة من الثغرات المكتشفة.

        معايير التصفية:
        1. الثغرات في نطاقات موثوقة (trusted domains مثل googleapis.com)
        2. الثغرات منخفضة الخطورة بدون دليل (evidence)
        3. الثغرات المكررة
        """
        trusted_domains = [
            "googleapis.com", "gstatic.com", "google.com",
            "android.com", "googletagmanager.com",
            "firebaseio.com", "firebase.google.com",
            "apple.com", "icloud.com",
        ]

        filtered = []
        seen = set()

        all_findings = []
        for vuln in vulnerabilities:
            all_findings.append({"type": "vulnerability", **vuln})
        for issue in api_issues:
            all_findings.append({"type": "api_issue", **issue})

        for finding in all_findings:
            finding_key = f"{finding.get('type', '')}:{finding.get('url', '')}:{finding.get('alert', finding.get('type', ''))}"
            if finding_key in seen:
                continue
            seen.add(finding_key)

            url = finding.get("url", "")
            if any(trusted in url for trusted in trusted_domains):
                continue

            risk = str(finding.get("risk", finding.get("severity", ""))).lower()
            evidence = finding.get("evidence", finding.get("description", ""))
            if risk in ("low", "informational") and not evidence:
                continue

            filtered.append(finding)

        return filtered

    def _generate_final_report(self, pipeline_results, state):
        """
        يولّد تقريراً أمنياً نهائياً باستخدام LLM.
        يجمع نتائج جميع المراحل ويقدم تحليلاً شاملاً.
        """
        import json as _json

        stages_summary = {}
        for stage_name, stage_data in pipeline_results.get("stages", {}).items():
            tools_run = len(stage_data.get("tools", []))
            stages_summary[stage_name] = {
                "name": stage_data.get("name", ""),
                "tools_count": tools_run,
                "status": stage_data.get("status", ""),
            }

        secrets_count = len(pipeline_results.get("secrets_found", []))
        vulns_count = len(pipeline_results.get("vulnerabilities", []))
        api_issues_count = len(pipeline_results.get("api_issues", []))
        filtered_count = len(pipeline_results.get("filtered_vulnerabilities", []))

        messages = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": (
                f"نتائج Pipeline فحص أمان تطبيق الهاتف:\n\n"
                f"== ملخص المراحل ==\n{_json.dumps(stages_summary, indent=2, ensure_ascii=False)}\n\n"
                f"== الأسرار المكتشفة ({secrets_count}) ==\n"
                f"{_json.dumps(pipeline_results.get('secrets_found', [])[:20], indent=2, ensure_ascii=False)}\n\n"
                f"== الثغرات المكتشفة ({vulns_count}) ==\n"
                f"{_json.dumps(pipeline_results.get('vulnerabilities', [])[:20], indent=2, ensure_ascii=False)}\n\n"
                f"== مشاكل API ({api_issues_count}) ==\n"
                f"{_json.dumps(pipeline_results.get('api_issues', [])[:20], indent=2, ensure_ascii=False)}\n\n"
                f"== الثغرات المؤكدة بعد التصفية ({filtered_count}) ==\n"
                f"{_json.dumps(pipeline_results.get('filtered_vulnerabilities', [])[:20], indent=2, ensure_ascii=False)}\n\n"
                f"المهمة: {state.goal}\n\n"
                f"قدّم تقريراً أمنياً شاملاً ومفصلاً يتضمن:\n"
                f"1. ملخص تنفيذي\n"
                f"2. تحليل كل مرحلة من مراحل الفحص\n"
                f"3. قائمة الثغرات المؤكدة مع مستوى الخطورة والتوصيات\n"
                f"4. الأسرار المكشوفة وتأثيرها\n"
                f"5. مشاكل API وطرق استغلالها\n"
                f"6. توصيات الإصلاح\n"
                f"7. ترتيب الأولويات للإصلاح"
            )},
        ]
        return self._call_llm(messages)

    def _format_pipeline_summary(self, pipeline_results):
        """
        يولّد ملخصاً نصياً للنتائج (بدون LLM).
        يستخدم عندما لا يكون LLM متاحاً.
        """
        lines = ["== تقرير فحص أمان تطبيق الهاتف ==\n"]

        for stage_name, stage_data in pipeline_results.get("stages", {}).items():
            lines.append(f"\n--- {stage_data.get('name', stage_name)} ---")
            lines.append(f"  الحالة: {stage_data.get('status', 'unknown')}")
            lines.append(f"  الأدوات المنفذة: {len(stage_data.get('tools', []))}")

        secrets = pipeline_results.get("secrets_found", [])
        lines.append(f"\n--- الأسرار المكتشفة: {len(secrets)} ---")
        for s in secrets[:10]:
            lines.append(f"  - {s}")

        vulns = pipeline_results.get("vulnerabilities", [])
        lines.append(f"\n--- الثغرات: {len(vulns)} ---")
        for v in vulns[:10]:
            lines.append(f"  - {v}")

        api_issues = pipeline_results.get("api_issues", [])
        lines.append(f"\n--- مشاكل API: {len(api_issues)} ---")
        for a in api_issues[:10]:
            lines.append(f"  - {a}")

        filtered = pipeline_results.get("filtered_vulnerabilities", [])
        lines.append(f"\n--- الثغرات المؤكدة بعد التصفية: {len(filtered)} ---")
        for f_item in filtered[:10]:
            lines.append(f"  - {f_item}")

        return "\n".join(lines)



# ============================================================
# مُنسق الوكلاء الأمنيين
# ============================================================

class SecurityAgentRouter:
    """
    موجه الوكلاء الأمنيين (Security Agent Router)
    -------------------------------------------
    يوجه المهمة إلى الوكيل الأمني المناسب بناءً على نوع المهمة.

    الاستخدام:
        router = SecurityAgentRouter()
        agent = router.get_agent("pentest")
        result = agent.run(state)
    """

    AGENT_TYPES = {
        "pentest": SecurityPentestAgent,
        "audit": SecurityAuditAgent,
        "reversing": SecurityReversingAgent,
        "mobile": MobileSecurityAgent,
        "pipeline": MobileSecurityAgent,  # pipeline mode = mobile agent with full 4-stage pipeline
    }

    KEYWORDS = {
        "pentest": [
            "pentest", "penetration", "اختراق", "nmap", "scan", "recon",
            "network", "شبكة", "port", "منفذ", "vulnerability scan",
        ],
        "audit": [
            "audit", "sast", "code review", "تدقيق", "كود", "ثغرة",
            "vulnerability", "secret", "dependency", "أسرار",
        ],
        "reversing": [
            "reverse", "decompile", "هندسة عكسية", "binary", "ثنائي",
            "disassemble", "elf", "ghidra", "ida",
        ],
        "mobile": [
            "mobile", "android", "apk", "ios", "ipa", "هاتف",
            "تطبيق", "manifest", "mobsf",
        ],
        "pipeline": [
            "pipeline", "فحص شامل", "full scan", "complete analysis",
            "apkleaks", "frida", "drozer", "sca", "trivy",
            "network traffic", "حركة الشبكة", "pcap", "mitmproxy",
            "api security", "أمان api", "zap", "sqlmap", "akto",
            "4 stages", "4 مراحل", "pipeline كامل",
        ],
    }

    def __init__(self, llm: Optional[Any] = None):
        self.llm = llm
        self.logger = logging.getLogger("security_router")

    def detect_agent_type(self, goal: str) -> str:
        """تحديد نوع الوكيل المناسب بناءً على الهدف."""
        goal_lower = goal.lower()
        scores = {agent_type: 0 for agent_type in self.AGENT_TYPES}

        for agent_type, keywords in self.KEYWORDS.items():
            for kw in keywords:
                if kw in goal_lower:
                    scores[agent_type] += 1

        best_type = max(scores, key=scores.get)
        if scores[best_type] == 0:
            return "audit"  # افتراضي

        return best_type

    def get_agent(self, agent_type: str) -> BaseAgent:
        """الحصول على وكيل من نوع محدد."""
        agent_class = self.AGENT_TYPES.get(agent_type, SecurityAuditAgent)
        return agent_class(llm=self.llm)

    def run(self, goal: str, state: Optional[AgentState] = None) -> Dict[str, Any]:
        """تشغيل الوكيل المناسب تلقائياً."""
        agent_type = self.detect_agent_type(goal)
        self.logger.info(f"Detected agent type: {agent_type} for goal: {goal}")

        agent = self.get_agent(agent_type)
        if state is None:
            state = AgentState(goal=goal)

        result = agent.run(state)
        return {
            "agent_type": agent_type,
            "agent_name": agent.name,
            "result": result.to_dict(),
        }
