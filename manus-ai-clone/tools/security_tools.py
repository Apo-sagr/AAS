"""
أدوات الأمن السيبراني وفحص الثغرات لوكيل Manus AI
Security & Vulnerability Scanning Tools for Manus AI Agent

هذا الملف يحتوي على أدوات فحص الثغرات في الكود (SAST)،
فحص الثغرات المعروفة (CVE)، وأدوات تحليل الأمان.
"""

import os
import re
import json
import subprocess
import tempfile
import shutil
from typing import Dict, List, Optional, Any
from dataclasses import dataclass


@dataclass
class Vulnerability:
    """يمثل ثغرة أمنية مكتشفة."""
    title: str
    severity: str  # critical, high, medium, low, info
    category: str  # OWASP category, CWE, etc.
    description: str
    file_path: str = ""
    line_number: int = 0
    evidence: str = ""
    remediation: str = ""
    cvss_score: float = 0.0
    cwe_id: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "title": self.title,
            "severity": self.severity,
            "category": self.category,
            "description": self.description,
            "file_path": self.file_path,
            "line_number": self.line_number,
            "evidence": self.evidence,
            "remediation": self.remediation,
            "cvss_score": self.cvss_score,
            "cwe_id": self.cwe_id,
        }


# ===== أنماط الثغرات الشائعة للفحص الثابت =====

VULN_PATTERNS = {
    "sql_injection": {
        "patterns": [
            r'(?:execute|cursor\.execute|\.query)\s*\(\s*["\'].*?\+\s*',
            r'f["\'].*?SELECT.*?\{.*?\}.*?["\']',
            r'["\'].*?SELECT.*?%s.*?["\'].*?%.*',
        ],
        "cwe": "CWE-89",
        "severity": "critical",
        "title": "SQL Injection",
        "description": "استخدام استعلام SQL مباشر مع مدخلات المستخدم دون معاملات (parameterized queries).",
        "remediation": "استخدم استعلامات معاملات (parameterized queries) أو ORM بدلاً من بناء الاستعلامات بنصوص.",
    },
    "hardcoded_secrets": {
        "patterns": [
            r'(?:password|passwd|pwd|secret|api_key|apikey|token|private_key)\s*=\s*["\'][^"\']{8,}["\']',
            r'AKIA[0-9A-Z]{16}',
            r'-----BEGIN (?:RSA |EC |)PRIVATE KEY-----',
            r'ghp_[a-zA-Z0-9]{36}',
            r'sk-[a-zA-Z0-9]{48}',
        ],
        "cwe": "CWE-798",
        "severity": "high",
        "title": "Hardcoded Credentials",
        "description": "بيانات اعتماد أو أسرار مضمّنة في الكود.",
        "remediation": "استخدم متغيرات البيئة أو مدير أسرار (secrets manager) بدلاً من تضمين الأسرار في الكود.",
    },
    "command_injection": {
        "patterns": [
            r'os\.system\s*\(',
            r'subprocess\.(?:call|run|Popen)\s*\(\s*["\'].*?\+\s*',
            r'os\.popen\s*\(',
            r'eval\s*\(\s*(?:input|request|sys\.argv)',
        ],
        "cwe": "CWE-78",
        "severity": "critical",
        "title": "Command Injection",
        "description": "تنفيذ أوامر نظام مع مدخلات غير موثوقة.",
        "remediation": "استخدم subprocess.run مع قائمة معاملات (list of args) بدلاً من سلسلة نصية. تجنب os.system.",
    },
    "path_traversal": {
        "patterns": [
            r'open\s*\(\s*(?:request\.|input\(|os\.path\.join\s*\(.*request\.)',
            r'os\.path\.join\s*\(\s*.*(?:request\.|input\(|sys\.argv)',
        ],
        "cwe": "CWE-22",
        "severity": "high",
        "title": "Path Traversal",
        "description": "الوصول لملفات خارج المسار المسموح به باستخدام مدخلات المستخدم.",
        "remediation": "تحقق من المسار المطلق (absolute path) وتأكد من بقائه ضمن المسار المسموح.",
    },
    "xss_reflection": {
        "patterns": [
            r'(?:innerHTML|document\.write)\s*=\s*.*(?:request\.|input|location\.)',
            r'render_template_string\s*\(.*(?:request\.|input)',
            r'\|safe\b.*(?:request\.|input)',
        ],
        "cwe": "CWE-79",
        "severity": "high",
        "title": "Cross-Site Scripting (XSS)",
        "description": "عرض مدخلات المستخدم دون تطهير في صفحة HTML.",
        "remediation": "استخدم التهريب التلقائي (auto-escaping) أو تطهير المدخلات قبل العرض.",
    },
    "insecure_deserialization": {
        "patterns": [
            r'pickle\.loads?\s*\(',
            r'yaml\.load\s*\((?!.*Loader=yaml\.SafeLoader)',
            r'marshal\.loads?\s*\(',
        ],
        "cwe": "CWE-502",
        "severity": "critical",
        "title": "Insecure Deserialization",
        "description": "إلغاء تسلسل بيانات غير موثوقة قد يؤدي لتنفيذ كود.",
        "remediation": "استخدم تنسيقات آمنة مثل JSON أو استخدم yaml.safe_load. تجنب pickle مع بيانات غير موثوقة.",
    },
    "weak_crypto": {
        "patterns": [
            r'hashlib\.md5\s*\(',
            r'hashlib\.sha1\s*\(',
            r'Crypto\.Cipher\.DES\b',
            r'random\.random\s*\(\s*\)\s*\*',
        ],
        "cwe": "CWE-327",
        "severity": "medium",
        "title": "Weak Cryptography",
        "description": "استخدام خوارزميات تشفير أو تجزئة ضعيفة.",
        "remediation": "استخدم خوارزميات قوية: SHA-256 أو أعلى للتجزئة، AES للتشفير، secrets للمولدات العشوائية.",
    },
    "ssrf": {
        "patterns": [
            r'requests\.(?:get|post|put|delete)\s*\(\s*(?:request\.|input|f["\'])',
            r'urllib\.request\.urlopen\s*\(\s*(?:request\.|input)',
        ],
        "cwe": "CWE-918",
        "severity": "high",
        "title": "Server-Side Request Forgery (SSRF)",
        "description": "إجراء طلبات HTTP باستخدام مدخلات المستخدم دون قيود.",
        "remediation": "تحقق من عناوين URL المسموح بها وتجنب الوصول لعناوين داخلية.",
    },
}


class SASTScanner:
    """ماسح تحليل ثابت للكود (Static Application Security Testing) يعتمد على الأنماط."""

    def __init__(self):
        self.supported_languages = ["python", "javascript", "java", "go", "php", "ruby"]

    def scan_file(self, file_path: str) -> List[Vulnerability]:
        """يفحص ملف واحد للثغرات."""
        vulnerabilities = []
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                lines = f.readlines()
        except (IOError, OSError):
            return vulnerabilities

        for i, line in enumerate(lines, 1):
            for vuln_type, config in VULN_PATTERNS.items():
                for pattern in config["patterns"]:
                    if re.search(pattern, line, re.IGNORECASE):
                        vulnerabilities.append(Vulnerability(
                            title=config["title"],
                            severity=config["severity"],
                            category=config["cwe"],
                            description=config["description"],
                            file_path=file_path,
                            line_number=i,
                            evidence=line.strip(),
                            remediation=config["remediation"],
                            cwe_id=config["cwe"],
                        ))
                        break
        return vulnerabilities

    def scan_directory(self, dir_path: str, file_extensions: List[str] = None) -> List[Vulnerability]:
        """يفحص دليل كامل للثغرات."""
        if file_extensions is None:
            file_extensions = [".py", ".js", ".java", ".go", ".php", ".rb", ".ts", ".jsx", ".tsx"]

        all_vulns = []
        for root, dirs, files in os.walk(dir_path):
            if any(skip in root for skip in [".git", "node_modules", "__pycache__", ".venv", "venv"]):
                continue
            for file in files:
                if any(file.endswith(ext) for ext in file_extensions):
                    file_path = os.path.join(root, file)
                    vulns = self.scan_file(file_path)
                    all_vulns.extend(vulns)
        return all_vulns

    def scan_code_snippet(self, code: str, language: str = "python") -> List[Vulnerability]:
        """يفحص مقطع كود مباشر."""
        vulnerabilities = []
        lines = code.split("\n")
        for i, line in enumerate(lines, 1):
            for vuln_type, config in VULN_PATTERNS.items():
                for pattern in config["patterns"]:
                    if re.search(pattern, line, re.IGNORECASE):
                        vulnerabilities.append(Vulnerability(
                            title=config["title"],
                            severity=config["severity"],
                            category=config["cwe"],
                            description=config["description"],
                            file_path="<snippet>",
                            line_number=i,
                            evidence=line.strip(),
                            remediation=config["remediation"],
                            cwe_id=config["cwe"],
                        ))
                        break
        return vulnerabilities


class NucleiScanner:
    """ماسح الثغرات المعروفة باستخدام Nuclei."""

    def __init__(self, templates_dir: str = None):
        self.templates_dir = templates_dir
        self._nuclei_available = shutil.which("nuclei") is not None

    def scan_url(self, target_url: str, severity: str = "low,medium,high,critical",
                 tags: List[str] = None, rate_limit: int = 150) -> Dict[str, Any]:
        """يفحص URL مستهدف باستخدام Nuclei."""
        if not self._nuclei_available:
            return {"error": "nuclei not installed", "hint": "Install with: go install github.com/projectdiscovery/nuclei/v3/cmd/nuclei@latest"}

        cmd = ["nuclei", "-u", target_url, "-severity", severity, "-json", "-silent"]
        if self.templates_dir:
            cmd.extend(["-t", self.templates_dir])
        if tags:
            for tag in tags:
                cmd.extend(["-tags", tag])
        cmd.extend(["-rl", str(rate_limit)])

        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            findings = []
            for line in result.stdout.strip().split("\n"):
                if line:
                    try:
                        findings.append(json.loads(line))
                    except json.JSONDecodeError:
                        continue
            return {"findings": findings, "count": len(findings), "raw_output": result.stderr}
        except subprocess.TimeoutExpired:
            return {"error": "Scan timed out after 300 seconds"}
        except Exception as e:
            return {"error": str(e)}

    def get_available_templates(self) -> Dict[str, Any]:
        """يجلب قائمة قوالب Nuclei المتاحة."""
        if not self._nuclei_available:
            return {"error": "nuclei not installed"}
        try:
            result = subprocess.run(["nuclei", "-tl"], capture_output=True, text=True, timeout=60)
            tags = [t.strip() for t in result.stdout.strip().split("\n") if t.strip()]
            return {"tags": tags, "count": len(tags)}
        except Exception as e:
            return {"error": str(e)}


class DependencyScanner:
    """ماسح الثغرات في الحزم والتبعيات (Dependency Scanning)."""

    def __init__(self):
        self._safety_available = shutil.which("safety") is not None
        self._pip_audit_available = shutil.which("pip-audit") is not None

    def scan_python_requirements(self, requirements_file: str = "requirements.txt") -> Dict[str, Any]:
        """يفحص ملف requirements.txt للثغرات المعروفة في الحزم."""
        vulnerabilities = []

        if self._pip_audit_available:
            try:
                result = subprocess.run(
                    ["pip-audit", "-r", requirements_file, "--format", "json"],
                    capture_output=True, text=True, timeout=120
                )
                if result.stdout:
                    data = json.loads(result.stdout)
                    for dep in data.get("dependencies", []):
                        for vuln in dep.get("vulns", []):
                            vulnerabilities.append(Vulnerability(
                                title=f"Vulnerable dependency: {dep['name']}@{dep['version']}",
                                severity="high" if vuln.get("fix_versions") else "medium",
                                category="Dependency",
                                description=vuln.get("description", ""),
                                file_path=requirements_file,
                                evidence=f"{dep['name']}=={dep['version']}",
                                remediation=f"Upgrade {dep['name']} to {vuln.get('fix_versions', ['latest'])[0]}",
                                cwe_id=vuln.get("id", ""),
                            ).to_dict())
            except Exception as e:
                return {"error": str(e), "tool": "pip-audit"}

        elif self._safety_available:
            try:
                result = subprocess.run(
                    ["safety", "check", "--file", requirements_file, "--json"],
                    capture_output=True, text=True, timeout=120
                )
                if result.stdout:
                    data = json.loads(result.stdout)
                    for item in data:
                        vulnerabilities.append(Vulnerability(
                            title=f"Vulnerable: {item.get('package', '')} {item.get('vulnerable_version', '')}",
                            severity="high" if item.get("vuln_id", "").startswith("CVE") else "medium",
                            category="Dependency",
                            description=item.get("advisory", ""),
                            file_path=requirements_file,
                            evidence=item.get("analyzed_version", ""),
                            remediation=item.get("vulnerable_spec", "Upgrade to latest safe version"),
                        ).to_dict())
            except Exception as e:
                return {"error": str(e), "tool": "safety"}
        else:
            return {
                "error": "Neither pip-audit nor safety installed",
                "hint": "Install with: pip install pip-audit  or  pip install safety"
            }

        return {"vulnerabilities": vulnerabilities, "count": len(vulnerabilities)}

    def scan_npm_package_json(self, package_json_path: str = "package.json") -> Dict[str, Any]:
        """يفحص package.json للثغرات في حزم npm."""
        npm_available = shutil.which("npm") is not None
        if not npm_available:
            return {"error": "npm not installed"}

        try:
            result = subprocess.run(
                ["npm", "audit", "--json"],
                capture_output=True, text=True, timeout=120,
                cwd=os.path.dirname(os.path.abspath(package_json_path))
            )
            if result.stdout:
                data = json.loads(result.stdout)
                vulns = data.get("vulnerabilities", {})
                return {
                    "vulnerabilities": vulns,
                    "total": data.get("metadata", {}).get("vulnerabilities", {}),
                    "count": len(vulns),
                }
        except Exception as e:
            return {"error": str(e)}
        return {"vulnerabilities": [], "count": 0}


class SecretScanner:
    """ماسح الأسرار والبيانات الحساسة في الكود."""

    SECRET_PATTERNS = {
        "aws_access_key": (r"AKIA[0-9A-Z]{16}", "AWS Access Key"),
        "aws_secret_key": (r"(?i)aws_secret_access_key\s*=\s*['\"][A-Za-z0-9/+=]{40}['\"]", "AWS Secret Key"),
        "google_api_key": (r"AIza[0-9A-Za-z\-_]{35}", "Google API Key"),
        "github_token": (r"gh[pousr]_[A-Za-z0-9]{36}", "GitHub Token"),
        "openai_api_key": (r"sk-[A-Za-z0-9]{48}", "OpenAI API Key"),
        "slack_token": (r"xox[baprs]-[0-9A-Za-z-]{10,}", "Slack Token"),
        "stripe_key": (r"sk_live_[0-9A-Za-z]{24,}", "Stripe Secret Key"),
        "generic_password": (r"(?i)(password|passwd|pwd)\s*=\s*['\"][^'\"]{6,}['\"]", "Hardcoded Password"),
        "private_key_block": (r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |)PRIVATE KEY-----", "Private Key Block"),
        "jwt_token": (r"eyJ[A-Za-z0-9-_]+\.eyJ[A-Za-z0-9-_]+\.[A-Za-z0-9-_]+", "JWT Token"),
    }

    def scan_file(self, file_path: str) -> List[Dict[str, Any]]:
        """يفحص ملف للأسرار المضمّنة."""
        secrets_found = []
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
                lines = content.split("\n")
        except (IOError, OSError):
            return secrets_found

        for i, line in enumerate(lines, 1):
            for secret_type, (pattern, name) in self.SECRET_PATTERNS.items():
                matches = re.finditer(pattern, line)
                for match in matches:
                    secrets_found.append({
                        "type": secret_type,
                        "name": name,
                        "file": file_path,
                        "line": i,
                        "value_preview": match.group()[:10] + "...",
                        "full_match_length": len(match.group()),
                    })
        return secrets_found

    def scan_directory(self, dir_path: str) -> List[Dict[str, Any]]:
        """يفحص دليل كامل للأسرار."""
        all_secrets = []
        for root, dirs, files in os.walk(dir_path):
            if any(skip in root for skip in [".git", "node_modules", "__pycache__", ".venv", "venv", "build", "dist"]):
                continue
            for file in files:
                if file.endswith((".py", ".js", ".ts", ".jsx", ".tsx", ".yml", ".yaml", ".json",
                                 ".env", ".sh", ".tf", ".cfg", ".conf", ".ini", ".xml", ".html")):
                    file_path = os.path.join(root, file)
                    secrets = self.scan_file(file_path)
                    all_secrets.extend(secrets)
        return all_secrets


# ===== دوال مساعدة للعرض والتقارير =====

def format_vulnerability_report(vulnerabilities: List[Vulnerability]) -> str:
    """يولّد تقرير نصي منسق بالثغرات المكتشفة."""
    if not vulnerabilities:
        return "لم يتم اكتشاف ثغرات."

    severity_order = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}
    sorted_vulns = sorted(vulnerabilities, key=lambda v: severity_order.get(v.severity, 5))

    lines = [f"# تقرير فحص الثغرات\n"]
    lines.append(f"إجمالي الثغرات المكتشفة: {len(vulnerabilities)}\n")

    severity_counts = {}
    for v in vulnerabilities:
        severity_counts[v.severity] = severity_counts.get(v.severity, 0) + 1

    lines.append("## ملخص حسب الخطورة:")
    for sev in ["critical", "high", "medium", "low", "info"]:
        if sev in severity_counts:
            lines.append(f"  - {sev.upper()}: {severity_counts[sev]}")
    lines.append("")

    lines.append("## التفاصيل:")
    for i, vuln in enumerate(sorted_vulns, 1):
        lines.append(f"\n### {i}. [{vuln.severity.upper()}] {vuln.title}")
        lines.append(f"  - الفئة: {vuln.category}")
        lines.append(f"  - الملف: {vuln.file_path}:{vuln.line_number}")
        lines.append(f"  - الوصف: {vuln.description}")
        if vuln.evidence:
            lines.append(f"  - الدليل: {vuln.evidence}")
        lines.append(f"  - الإصلاح: {vuln.remediation}")

    return "\n".join(lines)


# ===== واجهة الأدوات لوكيل Manus AI =====

SECURITY_TOOLS = {
    "sast_scan_file": {
        "description": "يفحص ملف كود للثغرات الأمنية (SQL injection, XSS, hardcoded secrets, etc.)",
        "function": lambda file_path: [v.to_dict() for v in SASTScanner().scan_file(file_path)],
        "params": {"file_path": "str - مسار الملف للفحص"},
    },
    "sast_scan_directory": {
        "description": "يفحص دليل كامل للثغرات الأمنية في جميع ملفات الكود",
        "function": lambda dir_path: [v.to_dict() for v in SASTScanner().scan_directory(dir_path)],
        "params": {"dir_path": "str - مسار الدليل للفحص"},
    },
    "sast_scan_code": {
        "description": "يفحص مقطع كود مباشر للثغرات الأمنية",
        "function": lambda code, language="python": [v.to_dict() for v in SASTScanner().scan_code_snippet(code, language)],
        "params": {"code": "str - الكود المراد فحصه", "language": "str - لغة البرمجة"},
    },
    "nuclei_scan": {
        "description": "يفحص URL مستهدف للثغرات المعروفة باستخدام Nuclei",
        "function": lambda url, severity="low,medium,high,critical": NucleiScanner().scan_url(url, severity),
        "params": {"url": "str - عنوان URL الهدف", "severity": "str - مستوى الخطورة"},
    },
    "dependency_scan_python": {
        "description": "يفحص ملف requirements.txt للثغرات في الحزم",
        "function": lambda req_file="requirements.txt": DependencyScanner().scan_python_requirements(req_file),
        "params": {"req_file": "str - مسار ملف requirements.txt"},
    },
    "dependency_scan_npm": {
        "description": "يفحص package.json للثغرات في حزم npm",
        "function": lambda pkg_path="package.json": DependencyScanner().scan_npm_package_json(pkg_path),
        "params": {"pkg_path": "str - مسار ملف package.json"},
    },
    "secret_scan_file": {
        "description": "يفحص ملف للأسرار والبيانات الحساسة المضمّنة",
        "function": lambda file_path: SecretScanner().scan_file(file_path),
        "params": {"file_path": "str - مسار الملف للفحص"},
    },
    "secret_scan_directory": {
        "description": "يفحص دليل كامل للأسرار والبيانات الحساسة المضمّنة",
        "function": lambda dir_path: SecretScanner().scan_directory(dir_path),
        "params": {"dir_path": "str - مسار الدليل للفحص"},
    },
}


def get_security_tool_descriptions() -> str:
    """يولّد وصف جميع الأدوات الأمنية المتاحة."""
    lines = ["== أدوات الأمن السيبراني والفحص =="]
    for name, info in SECURITY_TOOLS.items():
        lines.append(f"- {name}: {info['description']}")
        params = info.get("params", {})
        for pname, pdesc in params.items():
            lines.append(f"    {pname}: {pdesc}")
    return "\n".join(lines)


def execute_security_tool(tool_name: str, **kwargs) -> Dict[str, Any]:
    """ينفذ أداة أمنية بالاسم المحدد."""
    if tool_name not in SECURITY_TOOLS:
        return {"error": f"Unknown security tool: {tool_name}. Available: {list(SECURITY_TOOLS.keys())}"}
    try:
        tool = SECURITY_TOOLS[tool_name]
        result = tool["function"](**kwargs)
        return {"success": True, "tool": tool_name, "result": result}
    except Exception as e:
        return {"success": False, "tool": tool_name, "error": str(e)}
