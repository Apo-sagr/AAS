# ============================================================
# tools/reversing_tools.py — أدوات الهندسة العكسية وتحليل الثنائيات
# ============================================================
"""
أدوات الهندسة العكسية وتحليل الثنائيات للوكيل Manus AI Clone.

تتكامل هذه الأدوات مع:
- GhidraMCP (خادم MCP لبرنامج Ghidra)
- ida-pro-mcp (خادم MCP لبرنامج IDA Pro)
- LLM4Decompile (نموذج لغوي لفك التجميع)
- Gepetto (مساعد Ghidra/IDA)
- Binary Ninja MCP
- x64dbg MCP
- Frida (تحليل ديناميكي)
- objdump / readelf / strings (أدوات سطر الأوامر)

الاستخدام:
    from tools.reversing_tools import REVERSING_TOOLS, execute_reversing_tool
"""

import subprocess
import json
import re
import os
import shutil
import tempfile
import zipfile
from dataclasses import dataclass, field, asdict
from typing import Optional

# ============================================================
# هياكل البيانات
# ============================================================

@dataclass
class BinaryInfo:
    """معلومات عن ملف ثنائي."""
    file_path: str
    file_type: str = ""
    architecture: str = ""
    bits: int = 0
    endian: str = ""
    entry_point: str = ""
    sections: list = field(default_factory=list)
    imported_functions: list = field(default_factory=list)
    exported_functions: list = field(default_factory=list)
    libraries: list = field(default_factory=list)
    strings_interesting: list = field(default_factory=list)
    size_bytes: int = 0


@dataclass
class DisassemblyResult:
    """نتيجة فك التجميع."""
    function_name: str
    address: str
    instructions: list = field(default_factory=list)
    decompiled_code: str = ""


@dataclass
class ReversingFinding:
    """نتيجة تحليل الهندسة العكسية."""
    category: str
    title: str
    severity: str
    description: str
    evidence: str
    address: str = ""
    file_path: str = ""


# ============================================================
# أدوات تحليل الثنائيات الأساسية (بدون متطلبات خارجية)
# ============================================================

class BinaryAnalyzer:
    """تحليل الملفات الثنائية باستخدام أدوات سطر الأوامر."""

    @staticmethod
    def get_file_info(file_path: str) -> dict:
        """الحصول على معلومات الملف الثنائي باستخدام file و readelf."""
        result = {
            "file_path": file_path,
            "file_type": "",
            "architecture": "",
            "bits": 0,
            "endian": "",
            "entry_point": "",
            "sections": [],
            "size_bytes": 0,
        }

        if not os.path.exists(file_path):
            return {"error": f"File not found: {file_path}"}

        result["size_bytes"] = os.path.getsize(file_path)

        # استخدام الأمر file لتحديد نوع الملف
        try:
            proc = subprocess.run(
                ["file", file_path],
                capture_output=True, text=True, timeout=30
            )
            result["file_type"] = proc.stdout.strip()
        except Exception as e:
            result["file_type"] = f"Error: {e}"

        # استخدام readelf للحصول على تفاصيل ELF
        try:
            proc = subprocess.run(
                ["readelf", "-h", file_path],
                capture_output=True, text=True, timeout=30
            )
            elf_header = proc.stdout
            if "ELF" in elf_header:
                # استخراج المعمارية
                arch_match = re.search(r"Machine:\s+(.+)", elf_header)
                if arch_match:
                    result["architecture"] = arch_match.group(1).strip()

                # استخراج عدد البتات
                if "ELF 64" in elf_header:
                    result["bits"] = 64
                elif "ELF 32" in elf_header:
                    result["bits"] = 32

                # استخراج الترتيب (endian)
                if "Data:\s+2's complement, little endian" in elf_header:
                    result["endian"] = "little"
                elif "Data:\s+2's complement, big endian" in elf_header:
                    result["endian"] = "big"

                # استخراج نقطة الدخول
                entry_match = re.search(r"Entry point address:\s+(0x[0-9a-fA-F]+)", elf_header)
                if entry_match:
                    result["entry_point"] = entry_match.group(1)
        except Exception as e:
            pass

        # استخراج الأقسام (sections)
        try:
            proc = subprocess.run(
                ["readelf", "-S", file_path],
                capture_output=True, text=True, timeout=30
            )
            sections = []
            for line in proc.stdout.split("\n"):
                if "]" in line and "." in line:
                    parts = line.strip().split()
                    if len(parts) >= 2:
                        sections.append(parts[1] if parts[1].startswith(".") else parts[0])
            result["sections"] = sections
        except Exception:
            pass

        return result

    @staticmethod
    def extract_strings(file_path: str, min_length: int = 4, max_results: int = 500) -> dict:
        """استخراج النصوص من الملف الثنائي باستخدام strings."""
        if not os.path.exists(file_path):
            return {"error": f"File not found: {file_path}"}

        try:
            proc = subprocess.run(
                ["strings", "-n", str(min_length), file_path],
                capture_output=True, text=True, timeout=60
            )
            all_strings = proc.stdout.strip().split("\n")[:max_results]
        except Exception as e:
            return {"error": str(e)}

        # تصنيف النصوص المثيرة للاهتمام
        interesting = {
            "urls": [],
            "ip_addresses": [],
            "email_addresses": [],
            "file_paths": [],
            "api_keys_patterns": [],
            "registry_keys": [],
            "suspicious_commands": [],
        }

        url_pattern = re.compile(r"https?://[^\s]+")
        ip_pattern = re.compile(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b")
        email_pattern = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
        path_pattern = re.compile(r"[A-Z]:\\[^\s]+|/usr/[^\s]+|/etc/[^\s]+|/tmp/[^\s]+")
        api_key_pattern = re.compile(r"(?i)(api[_-]?key|secret|token|password|passwd|credential)[^\s]*[=:][^\s]*")
        registry_pattern = re.compile(r"(?i)(HKEY_|HKLM\\|HKCU\\|SOFTWARE\\)")
        cmd_pattern = re.compile(r"(?i)(cmd\.exe|powershell|/bin/sh|/bin/bash|wget|curl|exec|eval|system\()")

        for s in all_strings:
            if url_pattern.search(s):
                interesting["urls"].append(s)
            if ip_pattern.search(s):
                interesting["ip_addresses"].append(s)
            if email_pattern.search(s):
                interesting["email_addresses"].append(s)
            if path_pattern.search(s):
                interesting["file_paths"].append(s)
            if api_key_pattern.search(s):
                interesting["api_keys_patterns"].append(s)
            if registry_pattern.search(s):
                interesting["registry_keys"].append(s)
            if cmd_pattern.search(s):
                interesting["suspicious_commands"].append(s)

        # إزالة التكرارات
        for key in interesting:
            interesting[key] = list(set(interesting[key]))

        return {
            "total_strings": len(all_strings),
            "interesting_strings": interesting,
            "sample_strings": all_strings[:50],
        }

    @staticmethod
    def disassemble_function(file_path: str, function_name: str = "", address: str = "") -> dict:
        """فك تجميع دالة محددة باستخدام objdump."""
        if not os.path.exists(file_path):
            return {"error": f"File not found: {file_path}"}

        try:
            cmd = ["objdump", "-d", file_path]
            if address:
                cmd.extend(["--start-address", address])
            proc = subprocess.run(
                cmd,
                capture_output=True, text=True, timeout=60
            )
            output = proc.stdout

            # إذا تم تحديد اسم دالة، فلترة النتائج
            if function_name:
                lines = output.split("\n")
                in_function = False
                function_lines = []
                for line in lines:
                    if f"<{function_name}>:" in line:
                        in_function = True
                        function_lines.append(line)
                        continue
                    if in_function:
                        if line.strip() == "" or line.startswith("\n"):
                            break
                        function_lines.append(line)
                output = "\n".join(function_lines) if function_lines else "Function not found"

            return {
                "function_name": function_name or "all",
                "disassembly": output[:10000],  # حد أقصى للإخراج
            }
        except Exception as e:
            return {"error": str(e)}

    @staticmethod
    def list_imports_exports(file_path: str) -> dict:
        """استخراج الدوال المستوردة والمصدرة."""
        if not os.path.exists(file_path):
            return {"error": f"File not found: {file_path}"}

        imports = []
        exports = []

        # استخراج المستوردات باستخدام nm أو objdump
        try:
            proc = subprocess.run(
                ["nm", "-D", file_path],
                capture_output=True, text=True, timeout=30
            )
            for line in proc.stdout.split("\n"):
                parts = line.strip().split()
                if len(parts) >= 3:
                    if " U " in line or parts[1] == "U":
                        imports.append(parts[-1])
                    elif " T " in line or parts[1] == "T":
                        exports.append(parts[-1])
        except Exception:
            pass

        # محاولة بديلة باستخدام objdump
        if not imports and not exports:
            try:
                proc = subprocess.run(
                    ["objdump", "-T", file_path],
                    capture_output=True, text=True, timeout=30
                )
                for line in proc.stdout.split("\n"):
                    if "UND" in line:
                        parts = line.strip().split()
                        if parts:
                            imports.append(parts[-1])
                    elif "*ABS*" not in line and line.strip():
                        parts = line.strip().split()
                        if len(parts) >= 2:
                            exports.append(parts[-1])
            except Exception:
                pass

        return {
            "imports": list(set(imports))[:200],
            "exports": list(set(exports))[:200],
            "imports_count": len(set(imports)),
            "exports_count": len(set(exports)),
        }


# ============================================================
# تكامل GhidraMCP
# ============================================================

class GhidraMCPClient:
    """
    عميل للتكامل مع GhidraMCP Server.
    GhidraMCP يكشف عمليات Ghidra عبر بروتوكول MCP.

    المتطلبات:
        - تثبيت Ghidra
        - تثبيت إضافة GhidraMCP (https://github.com/LaurieWired/GhidraMCP)
        - تشغيل خادم MCP على المنفذ 8080 (افتراضي)

    الاستخدام:
        client = GhidraMCPClient(host="localhost", port=8080)
        result = client.decompile_function("main")
    """

    def __init__(self, host: str = "localhost", port: int = 8080):
        self.host = host
        self.port = port
        self.base_url = f"http://{host}:{port}"

    def _request(self, method: str, endpoint: str, data: dict = None) -> dict:
        """إرسال طلب إلى خادم GhidraMCP."""
        import urllib.request
        url = f"{self.base_url}{endpoint}"
        try:
            payload = json.dumps(data).encode() if data else None
            req = urllib.request.Request(url, data=payload, method=method)
            req.add_header("Content-Type", "application/json")
            with urllib.request.urlopen(req, timeout=60) as resp:
                return json.loads(resp.read().decode())
        except Exception as e:
            return {"error": str(e), "available": False}

    def is_available(self) -> bool:
        """التحقق من توفر خادم GhidraMCP."""
        result = self._request("GET", "/status")
        return "error" not in result

    def decompile_function(self, function_name: str) -> dict:
        """فك تجميع دالة باستخدام Ghidra."""
        return self._request("POST", "/decompile", {"function": function_name})

    def list_functions(self) -> dict:
        """قائمة جميع الدوال في البرنامج المحمل."""
        return self._request("GET", "/functions")

    def get_function_by_address(self, address: str) -> dict:
        """الحصول على دالة بواسطة العنوان."""
        return self._request("GET", f"/function/{address}")

    def disassemble(self, address: str) -> dict:
        """فك تجميع عند عنوان محدد."""
        return self._request("GET", f"/disassemble/{address}")

    def list_strings(self) -> dict:
        """قائمة النصوص المعرفة في Ghidra."""
        return self._request("GET", "/strings")

    def list_imports(self) -> dict:
        """قائمة المستوردات."""
        return self._request("GET", "/imports")

    def list_exports(self) -> dict:
        """قائمة المصدرات."""
        return self._request("GET", "/exports")

    def set_decompiler_option(self, option: str, value: str) -> dict:
        """تعيين خيار فك التجميع."""
        return self._request("POST", "/setOption", {"option": option, "value": value})


# ============================================================
# تكامل IDA Pro MCP
# ============================================================

class IDAProMCPClient:
    """
    عميل للتكامل مع IDA Pro MCP Server.
    IDA Pro MCP يكشف عمليات IDA Pro عبر بروتوكول MCP.

    المتطلبات:
        - تثبيت IDA Pro
        - تثبيت إضافة ida-pro-mcp (https://github.com/mrexodia/ida-pro-mcp)
        - تشغيل خادم MCP

    الاستخدام:
        client = IDAProMCPClient(host="localhost", port=13337)
        result = client.decompile_function("main")
    """

    def __init__(self, host: str = "localhost", port: int = 13337):
        self.host = host
        self.port = port
        self.base_url = f"http://{host}:{port}"

    def _request(self, method: str, endpoint: str, data: dict = None) -> dict:
        import urllib.request
        url = f"{self.base_url}{endpoint}"
        try:
            payload = json.dumps(data).encode() if data else None
            req = urllib.request.Request(url, data=payload, method=method)
            req.add_header("Content-Type", "application/json")
            with urllib.request.urlopen(req, timeout=60) as resp:
                return json.loads(resp.read().decode())
        except Exception as e:
            return {"error": str(e), "available": False}

    def is_available(self) -> bool:
        """التحقق من توفر خادم IDA Pro MCP."""
        result = self._request("GET", "/status")
        return "error" not in result

    def decompile_function(self, function_name_or_address: str) -> dict:
        """فك تجميع دالة باستخدام IDA Pro."""
        return self._request("GET", f"/decompile/{function_name_or_address}")

    def get_disassembly(self, address: str) -> dict:
        """الحصول على تفكيك التجميع."""
        return self._request("GET", f"/disassembly/{address}")

    def get_xrefs_to(self, address: str) -> dict:
        """الحصول على مراجع متقاطعة لعنوان."""
        return self._request("GET", f"/xrefs/{address}")

    def list_functions(self) -> dict:
        """قائمة جميع الدوال."""
        return self._request("GET", "/functions")

    def get_segment_info(self) -> dict:
        """معلومات الأقسام (segments)."""
        return self._request("GET", "/segments")


# ============================================================
# تكامل Frida للتحليل الديناميكي
# ============================================================

class FridaAnalyzer:
    """
    تحليل ديناميكي باستخدام Frida.
    Frida framework لحقن الكود ومراقبة التطبيقات.

    المتطلبات:
        - تثبيت frida-tools: pip install frida-tools
        - تثبيت frida على الهدف

    الاستخدام:
        analyzer = FridaAnalyzer()
        result = analyzer.spawn_and_trace("/path/to/binary")
    """

    @staticmethod
    def is_available() -> bool:
        """التحقق من تثبيت Frida."""
        return shutil.which("frida") is not None or shutil.which("frida-trace") is not None

    @staticmethod
    def list_processes() -> dict:
        """قائمة العمليات الجارية (للالحاق Frida بها)."""
        if not FridaAnalyzer.is_available():
            return {"error": "Frida not installed. Install with: pip install frida-tools"}
        try:
            proc = subprocess.run(
                ["frida-ps", "-a"],
                capture_output=True, text=True, timeout=30
            )
            return {"processes": proc.stdout.strip()}
        except Exception as e:
            return {"error": str(e)}

    @staticmethod
    def trace_api_calls(binary_path: str, api_pattern: str = "*") -> dict:
        """
        تتبع استدعاءات API في برنامج.
        يستخدم frida-trace لتتبع استدعاءات الدوال.
        """
        if not FridaAnalyzer.is_available():
            return {"error": "Frida not installed"}
        if not os.path.exists(binary_path):
            return {"error": f"Binary not found: {binary_path}"}

        try:
            # تشغيل frida-trace لمدة محدودة
            proc = subprocess.run(
                ["frida-trace", "-f", binary_path, "-i", api_pattern, "-o", "/dev/null"],
                capture_output=True, text=True, timeout=30
            )
            return {
                "stdout": proc.stdout[:5000],
                "stderr": proc.stderr[:5000],
            }
        except subprocess.TimeoutExpired:
            return {"status": "timeout", "message": "Trace completed (timeout reached)"}
        except Exception as e:
            return {"error": str(e)}


# ============================================================
# تحليل ELF للأمان
# ============================================================

class ELFSecurityAnalyzer:
    """تحليل خصائص الأمان في ملفات ELF."""

    SECURITY_FEATURES = {
        "NX": "منع التنفيذ في مناطق البيانات (Non-Executable Stack)",
        "PIE": "موقع تنفيذ مستقل (Position Independent Executable)",
        "RELRO": "إعادة قراءة فقط لإعادة المواقع (Relocation Read-Only)",
        "Stack Canary": "كناري المكدس (Stack Smashing Protection)",
        "FORTIFY": "حماية الدوال الحرجة (FORTIFY_SOURCE)",
    }

    @staticmethod
    def check_security_features(file_path: str) -> dict:
        """فحص ميزات الحماية في ملف ELF باستخدام checksec."""
        if not os.path.exists(file_path):
            return {"error": f"File not found: {file_path}"}

        results = {feature: {"enabled": False, "description": desc}
                   for feature, desc in ELFSecurityAnalyzer.SECURITY_FEATURES.items()}

        # محاولة استخدام checksec إذا كان متوفراً
        if shutil.which("checksec"):
            try:
                proc = subprocess.run(
                    ["checksec", "--file=" + file_path],
                    capture_output=True, text=True, timeout=30
                )
                output = proc.stdout + proc.stderr
                if "NX enabled" in output:
                    results["NX"]["enabled"] = True
                if "PIE enabled" in output:
                    results["PIE"]["enabled"] = True
                if "Full RELRO" in output or "Partial RELRO" in output:
                    results["RELRO"]["enabled"] = True
                    results["RELRO"]["level"] = "Full" if "Full RELRO" in output else "Partial"
                if "Canary found" in output:
                    results["Stack Canary"]["enabled"] = True
                if "FORTIFY" in output and "Yes" in output:
                    results["FORTIFY"]["enabled"] = True
                return results
            except Exception:
                pass

        # محاولة بديلة باستخدام readelf و objdump
        try:
            # فحص NX عبر قراءة رأس البرنامج
            proc = subprocess.run(
                ["readelf", "-l", file_path],
                capture_output=True, text=True, timeout=30
            )
            if "GNU_STACK" in proc.stdout:
                if "RWE" in proc.stdout or "RWX" in proc.stdout:
                    results["NX"]["enabled"] = False
                else:
                    results["NX"]["enabled"] = True

            # فحص PIE عبر نوع الملف
            proc2 = subprocess.run(
                ["readelf", "-h", file_path],
                capture_output=True, text=True, timeout=30
            )
            if "DYN" in proc2.stdout:
                results["PIE"]["enabled"] = True

            # فحص RELRO
            proc3 = subprocess.run(
                ["readelf", "-l", file_path],
                capture_output=True, text=True, timeout=30
            )
            if "GNU_RELRO" in proc3.stdout:
                results["RELRO"]["enabled"] = True
                # فحص BIND_NOW للـ Full RELRO
            proc4 = subprocess.run(
                ["readelf", "-d", file_path],
                capture_output=True, text=True, timeout=30
            )
            if "BIND_NOW" in proc4.stdout:
                results["RELRO"]["level"] = "Full"
            else:
                results["RELRO"]["level"] = "Partial"

            # فحص Stack Canary
            proc5 = subprocess.run(
                ["readelf", "-s", file_path],
                capture_output=True, text=True, timeout=30
            )
            if "__stack_chk_fail" in proc5.stdout:
                results["Stack Canary"]["enabled"] = True

            return results
        except Exception as e:
            return {"error": str(e), "partial_results": results}

    @staticmethod
    def generate_security_report(file_path: str) -> str:
        """إنشاء تقرير أمني للملف الثنائي."""
        features = ELFSecurityAnalyzer.check_security_features(file_path)

        if "error" in features and "partial_results" not in features:
            return f"خطأ في التحليل: {features['error']}"

        report_lines = [
            f"# تقرير أمني للملف الثنائي: {os.path.basename(file_path)}",
            f"المسار: {file_path}",
            "",
            "## ميزات الحماية:",
            "",
        ]

        for feature, info in features.items():
            if feature == "error":
                continue
            status = "✅ مفعّل" if info.get("enabled") else "❌ معطل"
            level = f" ({info.get('level')})" if info.get("level") else ""
            report_lines.append(f"- **{feature}**: {status}{level}")
            report_lines.append(f"  - {info.get('description', '')}")

        # تحديد مستوى الخطورة
        disabled = [f for f, v in features.items()
                    if isinstance(v, dict) and not v.get("enabled") and f != "error"]
        if disabled:
            report_lines.extend([
                "",
                "## ⚠️ تحذيرات أمنية:",
                f"الميزات المعطلة: {', '.join(disabled)}",
                "يوصى بتمكين جميع ميزات الحماية لتقليل سطح الهجوم.",
            ])
        else:
            report_lines.append("\nجميع ميزات الحماية مفعّلة. ✅")

        return "\n".join(report_lines)


# ============================================================
# LLM4Decompile — فك التجميع بالذكاء الاصطناعي
# ============================================================

class LLM4DecompileClient:
    """
    استخدام LLM4Decompile لفك التجميع بالذكاء الاصطناعي.
    LLM4Decompile نموذج لغوي مدرّب خصيصاً لفك التجميع.

    المتطلبات:
        - تثبيت transformers و torch
        - تحميل نموذج LLV4Decompile من HuggingFace

    الموقع: https://github.com/albertan027/LLM4Decompile
    """

    def __init__(self, model_name: str = "LLM4Decompile/LLM4Decompile-End-v1.9b"):
        self.model_name = model_name
        self._model = None
        self._tokenizer = None

    def _load_model(self):
        """تحميل النموذج (lazy loading)."""
        if self._model is None:
            try:
                import torch
                from transformers import AutoTokenizer, AutoModelForCausalLM
                self._tokenizer = AutoTokenizer.from_pretrained(self.model_name, trust_remote_code=True)
                self._model = AutoModelForCausalLM.from_pretrained(
                    self.model_name,
                    trust_remote_code=True,
                    torch_dtype=torch.bfloat16,
                )
                return True
            except Exception as e:
                return False
        return True

    def decompile(self, assembly_code: str) -> dict:
        """فك تجميع كود تجميع إلى كود C."""
        if not self._load_model():
            return {
                "error": "LLM4Decompile model not available. Install with: pip install torch transformers",
                "hint": "Download model from: https://huggingface.co/LLM4Decompile"
            }
        try:
            import torch
            inputs = self._tokenizer(assembly_code, return_tensors="pt")
            with torch.no_grad():
                outputs = self._model.generate(**inputs, max_new_tokens=512)
            decompiled = self._tokenizer.decode(outputs[0], skip_special_tokens=True)
            return {"decompiled_code": decompiled}
        except Exception as e:
            return {"error": str(e)}


# ============================================================
# تعريف الأدوات للوكيل
# ============================================================

REVERSING_TOOLS = [
    {
        "name": "analyze_binary",
        "description": "تحليل ملف ثنائي (ELF/PE) واستخراج المعلومات الأساسية: المعمارية، الأقسام، نقطة الدخول",
        "function": "analyze_binary",
        "params": {
            "file_path": {"type": "string", "required": True, "description": "مسار الملف الثنائي"}
        }
    },
    {
        "name": "extract_strings_binary",
        "description": "استخراج النصوص من ملف ثنائي وتصنيفها (URLs, IPs, مفاتيح API, أوامر مشبوهة)",
        "function": "extract_strings_binary",
        "params": {
            "file_path": {"type": "string", "required": True, "description": "مسار الملف الثنائي"},
            "min_length": {"type": "integer", "required": False, "default": 4, "description": "أقل طول للنص"}
        }
    },
    {
        "name": "disassemble_function",
        "description": "فك تجميع دالة محددة من ملف ثنائي باستخدام objdump",
        "function": "disassemble_function",
        "params": {
            "file_path": {"type": "string", "required": True, "description": "مسار الملف الثنائي"},
            "function_name": {"type": "string", "required": False, "description": "اسم الدالة لفك تجميعها"}
        }
    },
    {
        "name": "list_imports_exports",
        "description": "استخراج الدوال المستوردة والمصدرة من ملف ثنائي",
        "function": "list_imports_exports",
        "params": {
            "file_path": {"type": "string", "required": True, "description": "مسار الملف الثنائي"}
        }
    },
    {
        "name": "check_elf_security",
        "description": "فحص ميزات الحماية في ملف ELF (NX, PIE, RELRO, Stack Canary, FORTIFY)",
        "function": "check_elf_security",
        "params": {
            "file_path": {"type": "string", "required": True, "description": "مسار الملف ELF"}
        }
    },
    {
        "name": "ghidra_decompile",
        "description": "فك تجميع دالة باستخدام GhidraMCP (يتطلب خادم GhidraMCP قيد التشغيل)",
        "function": "ghidra_decompile",
        "params": {
            "function_name": {"type": "string", "required": True, "description": "اسم الدالة لفك تجميعها"},
            "host": {"type": "string", "required": False, "default": "localhost"},
            "port": {"type": "integer", "required": False, "default": 8080}
        }
    },
    {
        "name": "ghidra_list_functions",
        "description": "قائمة جميع الدوال في البرنامج المحمل في Ghidra (يتطلب GhidraMCP)",
        "function": "ghidra_list_functions",
        "params": {
            "host": {"type": "string", "required": False, "default": "localhost"},
            "port": {"type": "integer", "required": False, "default": 8080}
        }
    },
    {
        "name": "ida_decompile",
        "description": "فك تجميع دالة باستخدام IDA Pro MCP (يتطلب خادم IDA Pro MCP قيد التشغيل)",
        "function": "ida_decompile",
        "params": {
            "function_name": {"type": "string", "required": True, "description": "اسم أو عنوان الدالة"},
            "host": {"type": "string", "required": False, "default": "localhost"},
            "port": {"type": "integer", "required": False, "default": 13337}
        }
    },
    {
        "name": "frida_list_processes",
        "description": "قائمة العمليات الجارية باستخدام Frida (يتطلب تثبيت frida-tools)",
        "function": "frida_list_processes",
        "params": {}
    },
    {
        "name": "frida_trace_api",
        "description": "تتبع استدعاءات API في برنامج باستخدام Frida (يتطلب frida-tools)",
        "function": "frida_trace_api",
        "params": {
            "binary_path": {"type": "string", "required": True, "description": "مسار البرنامج"},
            "api_pattern": {"type": "string", "required": False, "default": "*"}
        }
    },
    {
        "name": "llm4decompile",
        "description": "فك تجميع كود تجميع إلى كود C باستخدام نموذج LLM4Decompile (يتطلب torch + transformers)",
        "function": "llm4decompile",
        "params": {
            "assembly_code": {"type": "string", "required": True, "description": "كود التجميع"}
        }
    },
]


# ============================================================
# دوال التنفيذ
# ============================================================

def get_reversing_tool_descriptions() -> str:
    """الحصول على وصف جميع أدوات الهندسة العكسية."""
    descriptions = []
    for tool in REVERSING_TOOLS:
        params_str = ", ".join(
            f"{name}: {info.get('type', 'any')}"
            for name, info in tool.get("params", {}).items()
        )
        descriptions.append(f"- {tool['name']}({params_str}): {tool['description']}")
    return "\n".join(descriptions)


def execute_reversing_tool(tool_name: str, **kwargs) -> str:
    """تنفيذ أداة هندسة عكسية."""
    try:
        if tool_name == "analyze_binary":
            result = BinaryAnalyzer.get_file_info(kwargs["file_path"])
            return json.dumps(result, indent=2, ensure_ascii=False)

        elif tool_name == "extract_strings_binary":
            min_len = kwargs.get("min_length", 4)
            result = BinaryAnalyzer.extract_strings(kwargs["file_path"], min_length=min_len)
            return json.dumps(result, indent=2, ensure_ascii=False)

        elif tool_name == "disassemble_function":
            result = BinaryAnalyzer.disassemble_function(
                kwargs["file_path"],
                function_name=kwargs.get("function_name", ""),
            )
            return json.dumps(result, indent=2, ensure_ascii=False)

        elif tool_name == "list_imports_exports":
            result = BinaryAnalyzer.list_imports_exports(kwargs["file_path"])
            return json.dumps(result, indent=2, ensure_ascii=False)

        elif tool_name == "check_elf_security":
            report = ELFSecurityAnalyzer.generate_security_report(kwargs["file_path"])
            return report

        elif tool_name == "ghidra_decompile":
            client = GhidraMCPClient(
                host=kwargs.get("host", "localhost"),
                port=kwargs.get("port", 8080)
            )
            result = client.decompile_function(kwargs["function_name"])
            return json.dumps(result, indent=2, ensure_ascii=False)

        elif tool_name == "ghidra_list_functions":
            client = GhidraMCPClient(
                host=kwargs.get("host", "localhost"),
                port=kwargs.get("port", 8080)
            )
            result = client.list_functions()
            return json.dumps(result, indent=2, ensure_ascii=False)

        elif tool_name == "ida_decompile":
            client = IDAProMCPClient(
                host=kwargs.get("host", "localhost"),
                port=kwargs.get("port", 13337)
            )
            result = client.decompile_function(kwargs["function_name"])
            return json.dumps(result, indent=2, ensure_ascii=False)

        elif tool_name == "frida_list_processes":
            result = FridaAnalyzer.list_processes()
            return json.dumps(result, indent=2, ensure_ascii=False)

        elif tool_name == "frida_trace_api":
            result = FridaAnalyzer.trace_api_calls(
                kwargs["binary_path"],
                api_pattern=kwargs.get("api_pattern", "*")
            )
            return json.dumps(result, indent=2, ensure_ascii=False)

        elif tool_name == "llm4decompile":
            client = LLM4DecompileClient()
            result = client.decompile(kwargs["assembly_code"])
            return json.dumps(result, indent=2, ensure_ascii=False)

        else:
            return f"Unknown reversing tool: {tool_name}"

    except Exception as e:
        return f"Error executing {tool_name}: {str(e)}"
