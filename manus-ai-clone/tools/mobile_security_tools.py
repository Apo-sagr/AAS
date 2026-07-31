"""
أدوات فحص تطبيقات الهاتف لوكيل Manus AI
Mobile Application Security Testing Tools for Manus AI Agent

يدعم فحص تطبيقات Android (APK) و iOS (IPA) باستخدام MobSF
و أدوات تحليل Android الأخرى.
"""

import os
import json
import re
import shutil
import subprocess
import tempfile
import zipfile
from typing import Dict, List, Optional, Any
from dataclasses import dataclass


@dataclass
class MobileVulnerability:
    """ثغرة في تطبيق هاتف."""
    title: str
    severity: str
    category: str
    description: str
    file: str = ""
    detail: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "title": self.title,
            "severity": self.severity,
            "category": self.category,
            "description": self.description,
            "file": self.file,
            "detail": self.detail,
        }


class MobSFScanner:
    """ماسح تطبيقات الهاتف باستخدام MobSF (Mobile Security Framework)."""

    def __init__(self, mobsf_url: str = "http://localhost:8000", api_key: str = ""):
        self.mobsf_url = mobsf_url
        self.api_key = api_key
        self._mobsf_cli = shutil.which("mobsf") is not None
        self._mobsf_docker = shutil.which("docker") is not None

    def is_available(self) -> bool:
        return self._mobsf_cli or self._mobsf_docker or bool(self.api_key)

    def _ensure_mobsf_running(self) -> bool:
        """يتحقق من تشغيل MobSF أو يشغله عبر Docker."""
        if self.api_key:
            return True

        if self._mobsf_docker:
            try:
                result = subprocess.run(
                    ["docker", "run", "-d", "-p", "8000:8000", "--name", "mobsf",
                     "opensecurity/mobile-security-framework-mobsf:latest"],
                    capture_output=True, text=True, timeout=60
                )
                if result.returncode == 0 or "already" in result.stderr.lower():
                    self.mobsf_url = "http://localhost:8000"
                    return True
            except Exception:
                pass
        return False

    def scan_apk(self, apk_path: str) -> Dict[str, Any]:
        """يفحص تطبيق Android (APK) باستخدام MobSF."""
        if not os.path.exists(apk_path):
            return {"error": f"APK file not found: {apk_path}"}

        if not self._ensure_mobsf_running():
            return {"error": "MobSF not available. Install via Docker: docker run -p 8000:8000 opensecurity/mobile-security-framework-mobsf:latest"}

        try:
            import urllib.request
            import urllib.error

            with open(apk_path, "rb") as f:
                files_data = f.read()

            boundary = "----ManusAI" + "A" * 16
            body = (
                f"--{boundary}\r\n"
                f'Content-Disposition: form-data; name="file"; filename="{os.path.basename(apk_path)}"\r\n'
                f"Content-Type: application/vnd.android.package-archive\r\n\r\n"
            ).encode() + files_data + f"\r\n--{boundary}--\r\n".encode()

            headers = {
                "Content-Type": f"multipart/form-data; boundary={boundary}",
            }
            if self.api_key:
                headers["Authorization"] = self.api_key

            req = urllib.request.Request(f"{self.mobsf_url}/api/v1/upload", data=body, headers=headers, method="POST")
            with urllib.request.urlopen(req, timeout=120) as response:
                upload_resp = json.loads(response.read().decode())

            scan_hash = upload_resp.get("hash", "")

            scan_body = json.dumps({"hash": scan_hash, "scan_type": "android"}).encode()
            scan_headers = {"Content-Type": "application/json"}
            if self.api_key:
                scan_headers["Authorization"] = self.api_key

            scan_req = urllib.request.Request(f"{self.mobsf_url}/api/v1/scan", data=scan_body, headers=scan_headers, method="POST")
            with urllib.request.urlopen(scan_req, timeout=600) as response:
                scan_resp = json.loads(response.read().decode())

            return {
                "app_name": upload_resp.get("file_name", ""),
                "scan_hash": scan_hash,
                "results": scan_resp,
                "static_analysis": scan_resp,
            }
        except Exception as e:
            return {"error": str(e), "hint": "Ensure MobSF is running and accessible"}

    def scan_ipa(self, ipa_path: str) -> Dict[str, Any]:
        """يفحص تطبيق iOS (IPA) باستخدام MobSF."""
        if not os.path.exists(ipa_path):
            return {"error": f"IPA file not found: {ipa_path}"}

        if not self._ensure_mobsf_running():
            return {"error": "MobSF not available"}

        try:
            import urllib.request

            with open(ipa_path, "rb") as f:
                files_data = f.read()

            boundary = "----ManusAI" + "A" * 16
            body = (
                f"--{boundary}\r\n"
                f'Content-Disposition: form-data; name="file"; filename="{os.path.basename(ipa_path)}"\r\n'
                f"Content-Type: application/octet-stream\r\n\r\n"
            ).encode() + files_data + f"\r\n--{boundary}--\r\n".encode()

            headers = {"Content-Type": f"multipart/form-data; boundary={boundary}"}
            if self.api_key:
                headers["Authorization"] = self.api_key

            req = urllib.request.Request(f"{self.mobsf_url}/api/v1/upload", data=body, headers=headers, method="POST")
            with urllib.request.urlopen(req, timeout=120) as response:
                upload_resp = json.loads(response.read().decode())

            scan_hash = upload_resp.get("hash", "")
            scan_body = json.dumps({"hash": scan_hash, "scan_type": "ios"}).encode()
            scan_headers = {"Content-Type": "application/json"}
            if self.api_key:
                scan_headers["Authorization"] = self.api_key

            scan_req = urllib.request.Request(f"{self.mobsf_url}/api/v1/scan", data=scan_body, headers=scan_headers, method="POST")
            with urllib.request.urlopen(scan_req, timeout=600) as response:
                scan_resp = json.loads(response.read().decode())

            return {
                "app_name": upload_resp.get("file_name", ""),
                "scan_hash": scan_hash,
                "results": scan_resp,
            }
        except Exception as e:
            return {"error": str(e)}


class AndroidStaticAnalyzer:
    """محلل ثابت لتطبيقات Android بدون MobSF (تحليل APK مباشر)."""

    ANDROID_PERMISSIONS_RISK = {
        "android.permission.READ_SMS": ("high", "قراءة الرسائل النصية"),
        "android.permission.SEND_SMS": ("critical", "إرسال رسائل SMS (قد يكلف المال)"),
        "android.permission.READ_CONTACTS": ("high", "قراءة جهات الاتصال"),
        "android.permission.WRITE_CONTACTS": ("high", "تعديل جهات الاتصال"),
        "android.permission.ACCESS_FINE_LOCATION": ("high", "تتبع الموقع الدقيق"),
        "android.permission.ACCESS_COARSE_LOCATION": ("medium", "تتبع الموقع التقريبي"),
        "android.permission.RECORD_AUDIO": ("high", "تسجيل الصوت (قد يستخدم للتنصت)"),
        "android.permission.CAMERA": ("high", "الوصول للكاميرا"),
        "android.permission.READ_EXTERNAL_STORAGE": ("medium", "قراءة التخزين الخارجي"),
        "android.permission.WRITE_EXTERNAL_STORAGE": ("medium", "كتابة التخزين الخارجي"),
        "android.permission.INTERNET": ("info", "الوصول للإنترنت"),
        "android.permission.READ_PHONE_STATE": ("high", "قراءة حالة الهاتف (IMEI، الرقم)"),
        "android.permission.CALL_PHONE": ("high", "إجراء مكالمات"),
        "android.permission.INSTALL_PACKAGES": ("critical", "تثبيت حزم (خطير جداً)"),
        "android.permission.READ_CALL_LOG": ("high", "قراءة سجل المكالمات"),
        "android.permission.PROCESS_OUTGOING_CALLS": ("high", "اعتراض المكالمات الصادرة"),
        "android.permission.SYSTEM_ALERT_WINDOW": ("high", "عرض نوافذ فوق التطبيقات"),
        "android.permission.ACCESS_NETWORK_STATE": ("info", "معرفة حالة الشبكة"),
        "android.permission.BLUETOOTH": ("medium", "الوصول للبلوتوث"),
        "android.permission.BLUETOOTH_ADMIN": ("high", "إدارة البلوتوث"),
        "android.permission.NFC": ("medium", "الوصول لـ NFC"),
        "android.permission.WAKE_LOCK": ("info", "منع الجهاز من النوم"),
        "android.permission.VIBRATE": ("info", "الاهتزاز"),
        "android.permission.RECEIVE_BOOT_COMPLETED": ("medium", "التشغيل عند بدء النظام"),
        "android.permission.MOUNT_UNMOUNT_FILESYSTEMS": ("critical", "تركيب/فصل أنظمة الملفات"),
        "android.permission.READ_LOGS": ("high", "قراءة سجلات النظام"),
        "android.permission.SET_PROCESS_LIMIT": ("high", "تحديد حدود العمليات"),
        "android.permission.DUMP": ("critical", "تفريغ حالة النظام"),
    }

    def __init__(self):
        self._apktool = shutil.which("apktool") is not None
        self._jadx = shutil.which("jadx") is not None
        self._aapt = shutil.which("aapt") is not None or shutil.which("aapt2") is not None

    def analyze_manifest(self, apk_path: str) -> Dict[str, Any]:
        """يحلل AndroidManifest.xml من APK."""
        if not os.path.exists(apk_path):
            return {"error": f"APK not found: {apk_path}"}

        result = {"apk": apk_path, "permissions": [], "activities": [], "services": [],
                  "receivers": [], "providers": [], "exported_components": [], "risks": []}

        if self._aapt:
            aapt = "aapt2" if shutil.which("aapt2") else "aapt"
            try:
                proc = subprocess.run(
                    [aapt, "dump", "permissions", apk_path],
                    capture_output=True, text=True, timeout=60
                )
                for line in proc.stdout.strip().split("\n"):
                    if line.startswith("uses-permission"):
                        parts = line.split()
                        if len(parts) >= 2:
                            perm = parts[1].lstrip("name=")
                            risk = self.ANDROID_PERMISSIONS_RISK.get(perm)
                            entry = {"permission": perm}
                            if risk:
                                entry["severity"] = risk[0]
                                entry["risk_description"] = risk[1]
                                result["risks"].append(MobileVulnerability(
                                    title=f"Permission: {perm}",
                                    severity=risk[0],
                                    category="Android Permission",
                                    description=risk[1],
                                ).to_dict())
                            result["permissions"].append(entry)
            except Exception as e:
                result["error"] = str(e)
        else:
            result["error"] = "aapt/aapt2 not installed. Install Android SDK build-tools."
            result["hint"] = "apt install aapt  or  install Android SDK"

        return result

    def decompile_apk(self, apk_path: str, output_dir: str = None) -> Dict[str, Any]:
        """يفك تجميع APK إلى كود Java."""
        if not os.path.exists(apk_path):
            return {"error": f"APK not found: {apk_path}"}

        if output_dir is None:
            output_dir = tempfile.mkdtemp(prefix="manus_apk_")

        if self._jadx:
            try:
                subprocess.run(
                    ["jadx", "-d", output_dir, apk_path],
                    capture_output=True, text=True, timeout=300
                )
                return {"output_dir": output_dir, "status": "decompiled with jadx"}
            except Exception as e:
                return {"error": str(e)}
        elif self._apktool:
            try:
                subprocess.run(
                    ["apktool", "d", apk_path, "-o", output_dir, "-f"],
                    capture_output=True, text=True, timeout=300
                )
                return {"output_dir": output_dir, "status": "decompiled with apktool"}
            except Exception as e:
                return {"error": str(e)}
        else:
            return {"error": "Neither jadx nor apktool installed", "hint": "Install jadx or apktool for decompilation"}

    def extract_urls_apis(self, apk_path: str) -> Dict[str, Any]:
        """يستخرج URLs ومفاتيح API من APK."""
        if not os.path.exists(apk_path):
            return {"error": f"APK not found: {apk_path}"}

        urls_found = set()
        api_keys_found = set()
        strings_found = []

        with tempfile.TemporaryDirectory() as tmpdir:
            try:
                with zipfile.ZipFile(apk_path, "r") as zf:
                    zf.extractall(tmpdir)
            except Exception as e:
                return {"error": str(e)}

            import re
            url_pattern = re.compile(r'https?://[^\s"\'<>()]+')
            api_key_patterns = [
                re.compile(r'AIza[0-9A-Za-z\-_]{35}'),
                re.compile(r'sk-[A-Za-z0-9]{48}'),
                re.compile(r'ghp_[A-Za-z0-9]{36}'),
                re.compile(r'AKIA[0-9A-Z]{16}'),
            ]

            for root, dirs, files in os.walk(tmpdir):
                for file in files:
                    try:
                        with open(os.path.join(root, file), "r", encoding="utf-8", errors="ignore") as f:
                            content = f.read()
                            for match in url_pattern.finditer(content):
                                urls_found.add(match.group())
                            for pattern in api_key_patterns:
                                for match in pattern.finditer(content):
                                    api_keys_found.add(match.group())
                    except Exception:
                        continue

        return {
            "apk": apk_path,
            "urls": list(urls_found),
            "api_keys": list(api_keys_found),
            "url_count": len(urls_found),
            "api_key_count": len(api_keys_found),
        }

    def analyze_apk(self, apk_path: str) -> Dict[str, Any]:
        """تحليل شامل لتطبيق Android."""
        result = {"apk": apk_path, "analysis": {}}

        result["analysis"]["manifest"] = self.analyze_manifest(apk_path)
        result["analysis"]["urls_apis"] = self.extract_urls_apis(apk_path)

        decompile_result = self.decompile_apk(apk_path)
        if "error" not in decompile_result:
            result["analysis"]["decompiled_code_dir"] = decompile_result.get("output_dir")
        else:
            result["analysis"]["decompile_error"] = decompile_result["error"]

        all_vulns = result["analysis"]["manifest"].get("risks", [])
        result["total_vulnerabilities"] = len(all_vulns)

        if result["analysis"]["urls_apis"]["api_key_count"] > 0:
            all_vulns.append(MobileVulnerability(
                title="Hardcoded API keys found",
                severity="high",
                category="Hardcoded Secrets",
                description=f"Found {result['analysis']['urls_apis']['api_key_count']} API keys in APK",
            ).to_dict())

        result["vulnerabilities"] = all_vulns
        return result


# ============================================================
# APKLeaks — استخراج الأسرار والمفاتيح من APK
# ============================================================

class APKLeaksScanner:
    """
    ماسح الأسرار في تطبيقات أندرويد باستخدام APKLeaks.

    يستخدم 50+ نمط regex لاستخراج:
    - مفاتيح Google API (AIza...)
    - مفاتيح AWS (AKIA...)
    - مفاتيح Slack tokens
    - مفاتيح Stripe
    - مفاتيح Twilio
    - مفاتيح GitHub (ghp_...)
    - مفاتيح OpenAI (sk-...)
    - مفاتيح Firebase
    - وعشرات الأنماط الأخرى
    """

    # أنماط regex إضافية لا يغطيها AndroidStaticAnalyzer
    EXTENDED_PATTERNS = {
        "slack_token": re.compile(r"xox[baprs]-[0-9a-zA-Z]{10,48}"),
        "stripe_key": re.compile(r"sk_live_[0-9a-zA-Z]{24}"),
        "stripe_publishable": re.compile(r"pk_live_[0-9a-zA-Z]{24}"),
        "twilio_sid": re.compile(r"AC[a-z0-9]{32}"),
        "twilio_token": re.compile(r"SK[a-z0-9]{32}"),
        "google_oauth": re.compile(r"ya29\.[0-9A-Za-z\-_]+"),
        "firebase_url": re.compile(r"[a-z0-9.\-]+\.firebaseio\.com"),
        "firebase_config": re.compile(r"AIza[0-9A-Za-z\-_]{35}"),
        "s3_bucket": re.compile(r"[a-z0-9.\-]+\.s3\.[a-z0-9\-]+\.amazonaws\.com"),
        "google_cloud_storage": re.compile(r"storage\.googleapis\.com/[a-z0-9\-_/.]+"),
        "sendgrid_key": re.compile(r"SG\.[a-zA-Z0-9_]{22}\.[a-zA-Z0-9_]{43}"),
        "mailgun_key": re.compile(r"key-[0-9a-zA-Z]{32}"),
        "jwt_token": re.compile(r"eyJ[a-zA-Z0-9_]+\.eyJ[a-zA-Z0-9_]+\.[a-zA-Z0-9_]+"),
        "private_key_block": re.compile(
            r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |)PRIVATE KEY-----"
        ),
        "azure_key": re.compile(r"AccountKey=[a-zA-Z0-9+/=]{88}"),
        "google_maps_key": re.compile(r"AIza[0-9A-Za-z\-_]{35}"),
        "facebook_token": re.compile(r"EAACEdEose0cBA[0-9A-Za-z]+"),
        "twitter_token": re.compile(r"[1-9][0-9]+-[0-9a-zA-Z]{40}"),
        "linkedin_key": re.compile(r"linkedin[a-zA-Z0-9_-]{20,}"),
        "paypal_token": re.compile(r"access_token\$production\$[0-9a-zA-Z]{28}"),
    }

    def __init__(self):
        self._apkleaks = shutil.which("apkleaks") is not None

    def is_available(self) -> bool:
        return self._apkleaks

    def scan_with_apkleaks(self, apk_path: str, output_json: str = None) -> Dict[str, Any]:
        """
        تشغيل أداة APKLeaks على ملف APK.
        تتطلب: pip install apkleaks
        """
        if not os.path.exists(apk_path):
            return {"error": f"APK not found: {apk_path}"}

        if not self._apkleaks:
            return {
                "error": "apkleaks not installed",
                "hint": "pip install apkleats  or  go install github.com/ddxv/apkleaks@latest",
            }

        if output_json is None:
            fd, output_json = tempfile.mkstemp(suffix=".json", prefix="apkleaks_")
            os.close(fd)

        try:
            result = subprocess.run(
                ["apkleaks", "-f", apk_path, "-o", output_json, "--json"],
                capture_output=True, text=True, timeout=300,
            )

            findings = {}
            if os.path.exists(output_json):
                with open(output_json, "r", encoding="utf-8", errors="ignore") as f:
                    findings = json.loads(f.read())

            return {
                "apk": apk_path,
                "findings": findings,
                "raw_output": result.stdout,
                "errors": result.stderr,
            }
        except subprocess.TimeoutExpired:
            return {"error": "APKLeaks scan timed out (300s)"}
        except Exception as e:
            return {"error": str(e)}
        finally:
            if os.path.exists(output_json):
                try:
                    os.unlink(output_json)
                except OSError:
                    pass

    def scan_with_regex(self, apk_path: str) -> Dict[str, Any]:
        """
        استخراج الأسرار من APK باستخدام أنماط regex المدمجة (بدون apkleaks CLI).
        بديل لا يتطلب تثبيت apkleaks.
        """
        if not os.path.exists(apk_path):
            return {"error": f"APK not found: {apk_path}"}

        secrets_found: Dict[str, List[str]] = {name: [] for name in self.EXTENDED_PATTERNS}

        with tempfile.TemporaryDirectory() as tmpdir:
            try:
                with zipfile.ZipFile(apk_path, "r") as zf:
                    zf.extractall(tmpdir)
            except Exception as e:
                return {"error": str(e)}

            for root, dirs, files in os.walk(tmpdir):
                for file in files:
                    filepath = os.path.join(root, file)
                    try:
                        with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
                            content = f.read()
                            for name, pattern in self.EXTENDED_PATTERNS.items():
                                for match in pattern.finditer(content):
                                    val = match.group()
                                    if val not in secrets_found[name]:
                                        secrets_found[name].append(val)
                    except Exception:
                        continue

        # إزالة الأنماط الفارغة
        secrets_found = {k: v for k, v in secrets_found.items() if v}

        return {
            "apk": apk_path,
            "secrets": secrets_found,
            "total_secret_types": len(secrets_found),
            "total_secrets": sum(len(v) for v in secrets_found.values()),
        }

    def scan(self, apk_path: str) -> Dict[str, Any]:
        """
        فحص شامل: يستخدم apkleaks CLI إن كان متاحاً، وإلا يستخدم regex المدمج.
        """
        if self._apkleaks:
            return self.scan_with_apkleaks(apk_path)
        return self.scan_with_regex(apk_path)


# ============================================================
# SCA Scanner — فحص مكونات الطرف الثالث (Software Composition Analysis)
# ============================================================

class SCAScanner:
    """
    ماسح التبعيات والثغرات في مكتبات الطرف الثالث.

    يستخدم:
    - Trivy (للفحص السريع عبر CLI)
    - OWASP Dependency-Check (إن كان متاحاً)
    - أنماط regex لاكتشاف المكتبات في الكود المفكوك
    """

    def __init__(self):
        self._trivy = shutil.which("trivy") is not None
        self._dependency_check = shutil.which("dependency-check") is not None

    def is_available(self) -> bool:
        return self._trivy or self._dependency_check

    def scan_with_trivy(self, target_path: str) -> Dict[str, Any]:
        """
        فحص مسار (مجلد الكود المفكوك أو APK) باستخدام Trivy.
        تتطلب: apt install trivy  أو  https://github.com/aquasecurity/trivy
        """
        if not os.path.exists(target_path):
            return {"error": f"Path not found: {target_path}"}

        if not self._trivy:
            return {
                "error": "trivy not installed",
                "hint": "apt install trivy  أو  curl -sfL https://raw.githubusercontent.com/aquasecurity/trivy/main/contrib/install.sh | sh",
            }

        try:
            result = subprocess.run(
                [
                    "trivy", "fs", "--format", "json",
                    "--severity", "HIGH,CRITICAL",
                    "--quiet", target_path,
                ],
                capture_output=True, text=True, timeout=300,
            )

            try:
                report = json.loads(result.stdout) if result.stdout.strip() else {}
            except json.JSONDecodeError:
                report = {"raw": result.stdout}

            vulnerabilities = []
            for target in report.get("Results", []):
                for vuln in target.get("Vulnerabilities", []):
                    vulnerabilities.append({
                        "vulnerability_id": vuln.get("VulnerabilityID", ""),
                        "package": vuln.get("PkgName", ""),
                        "installed_version": vuln.get("InstalledVersion", ""),
                        "fixed_version": vuln.get("FixedVersion", ""),
                        "severity": vuln.get("Severity", "unknown"),
                        "title": vuln.get("Title", ""),
                        "description": vuln.get("Description", "")[:500],
                        "cvss": vuln.get("CVSS", {}),
                        "cwe_ids": vuln.get("CweIDs", []),
                    })

            return {
                "target": target_path,
                "vulnerabilities": vulnerabilities,
                "total_vulnerabilities": len(vulnerabilities),
                "critical": sum(1 for v in vulnerabilities if v["severity"] == "CRITICAL"),
                "high": sum(1 for v in vulnerabilities if v["severity"] == "HIGH"),
            }
        except subprocess.TimeoutExpired:
            return {"error": "Trivy scan timed out (300s)"}
        except Exception as e:
            return {"error": str(e)}

    def scan_with_dependency_check(self, target_path: str, project_name: str = "android_app") -> Dict[str, Any]:
        """
        فحص باستخدام OWASP Dependency-Check.
        تتطلب: apt install dependency-check  أو  https://owasp.org/www-project-dependency-check/
        """
        if not os.path.exists(target_path):
            return {"error": f"Path not found: {target_path}"}

        if not self._dependency_check:
            return {"error": "dependency-check not installed"}

        output_dir = tempfile.mkdtemp(prefix="depcheck_")

        try:
            result = subprocess.run(
                [
                    "dependency-check",
                    "--project", project_name,
                    "--scan", target_path,
                    "--format", "JSON",
                    "--out", output_dir,
                    "--noupdate",
                ],
                capture_output=True, text=True, timeout=600,
            )

            json_files = [f for f in os.listdir(output_dir) if f.endswith(".json")]
            if not json_files:
                return {"error": "No report generated", "stderr": result.stderr}

            with open(os.path.join(output_dir, json_files[0]), "r") as f:
                report = json.loads(f.read())

            dependencies = report.get("dependencies", [])
            vulnerabilities = []
            for dep in dependencies:
                for vuln in dep.get("vulnerabilities", []):
                    vulnerabilities.append({
                        "name": vuln.get("Name", ""),
                        "severity": vuln.get("severity", "unknown"),
                        "cvss": vuln.get("cvssv3", {}).get("baseScore", 0.0),
                        "description": vuln.get("description", "")[:500],
                        "package": dep.get("fileName", ""),
                    })

            return {
                "target": target_path,
                "vulnerabilities": vulnerabilities,
                "total_vulnerabilities": len(vulnerabilities),
            }
        except Exception as e:
            return {"error": str(e)}
        finally:
            shutil.rmtree(output_dir, ignore_errors=True)

    def scan_dependencies(self, target_path: str) -> Dict[str, Any]:
        """
        فحص التبعيات — يستخدم Trivy أولاً (أسرع)، ثم Dependency-Check كبديل.
        """
        if self._trivy:
            return self.scan_with_trivy(target_path)
        elif self._dependency_check:
            return self.scan_with_dependency_check(target_path)
        return {
            "error": "Neither trivy nor dependency-check installed",
            "hint": "Install trivy: apt install trivy  أو  Install OWASP Dependency-Check",
        }


# ============================================================
# Drozer Scanner — الاختبار الديناميكي لمكونات أندرويد
# ============================================================

class DrozerScanner:
    """
    ماسح ديناميكي لمكونات أندرويد باستخدام Drozer.

    يختبر:
    - المكونات المُصدّرة (Exported Activities, Services, Receivers, Providers)
    - حقن Intents
    - ثغرات Content Providers (SQL injection, path traversal)
    - ثغرات Broadcast
    - ثغرات Service

    تتطلب:
    - drozer CLI مثبت: pip install drozer
    - drozer agent مثبت على المحاكي/الجهاز
    - ADB متصل
    """

    def __init__(self, drozer_path: str = "drozer"):
        self._drozer = shutil.which(drozer_path) is not None
        self._drozer_path = drozer_path
        self._adb = shutil.which("adb") is not None

    def is_available(self) -> bool:
        return self._drozer and self._adb

    def _run_drozer(self, command: str, timeout: int = 120) -> Dict[str, Any]:
        """تنفيذ أمر drozer console."""
        if not self._drozer:
            return {"error": "drozer not installed", "hint": "pip install drozer"}
        try:
            result = subprocess.run(
                [self._drozer_path, "console", "run", command],
                capture_output=True, text=True, timeout=timeout,
            )
            return {
                "output": result.stdout,
                "error": result.stderr,
                "exit_code": result.returncode,
            }
        except subprocess.TimeoutExpired:
            return {"error": "drozer command timed out"}
        except Exception as e:
            return {"error": str(e)}

    def get_attack_surface(self, package_name: str) -> Dict[str, Any]:
        """
        الحصول على سطح الهجوم لتطبيق ما (المكونات المُصدّرة).
        """
        result = self._run_drozer(f"run app.attack.surface -p {package_name}")
        if "error" in result:
            return result
        return {
            "package": package_name,
            "attack_surface": result["output"],
        }

    def test_exported_activities(self, package_name: str) -> Dict[str, Any]:
        """
        اختبار الأنشطة المُصدّرة — حقن intents.
        """
        result = self._run_drozer(
            f"run app.activity.info -p {package_name} -i",
        )
        if "error" in result:
            return result
        return {
            "package": package_name,
            "exported_activities": result["output"],
        }

    def test_content_providers(self, package_name: str) -> Dict[str, Any]:
        """
        اختبار Content Providers — SQL injection و path traversal.
        """
        result = self._run_drozer(
            f"run app.provider.info -p {package_name}",
        )
        if "error" in result:
            return result

        # محاولة استخراج البيانات
        query_result = self._run_drozer(
            f"run app.provider.query content://{package_name}/",
        )

        return {
            "package": package_name,
            "providers_info": result["output"],
            "query_attempt": query_result.get("output", ""),
        }

    def test_sql_injection(self, package_name: str, provider_uri: str) -> Dict[str, Any]:
        """
        اختبار حقن SQL على Content Provider محدد.
        """
        # محاولة حقن بسيطة
        payloads = ["' OR '1'='1", "' UNION SELECT null--", "1; DROP TABLE--"]
        results = []
        for payload in payloads:
            result = self._run_drozer(
                f"run app.provider.query {provider_uri} --selection \"{payload}\"",
                timeout=30,
            )
            results.append({
                "payload": payload,
                "response": result.get("output", result.get("error", "")),
            })
        return {
            "provider_uri": provider_uri,
            "injection_results": results,
        }

    def test_services(self, package_name: str) -> Dict[str, Any]:
        """
        اختبار الخدمات المُصدّرة.
        """
        result = self._run_drozer(
            f"run app.service.info -p {package_name} -i",
        )
        if "error" in result:
            return result
        return {
            "package": package_name,
            "exported_services": result["output"],
        }

    def scan_package(self, package_name: str) -> Dict[str, Any]:
        """
        فحص شامل لحزمة أندرويد عبر Drozer.
        ينفذ: attack surface + activities + providers + services.
        """
        results = {"package": package_name, "tests": {}}

        # 1. سطح الهجوم
        surface = self.get_attack_surface(package_name)
        results["tests"]["attack_surface"] = surface

        # 2. الأنشطة المُصدّرة
        activities = self.test_exported_activities(package_name)
        results["tests"]["exported_activities"] = activities

        # 3. Content Providers
        providers = self.test_content_providers(package_name)
        results["tests"]["content_providers"] = providers

        # 4. الخدمات المُصدّرة
        services = self.test_services(package_name)
        results["tests"]["exported_services"] = services

        return results


# ============================================================
# Network Traffic Analyzer — تحليل حركة المرور الشبكية
# ============================================================

class NetworkTrafficAnalyzer:
    """
    محلل حركة المرور الشبكية الملتقطة من تطبيق أندرويد.

    يحلل ملفات PCAP (من mitmproxy أو Burp Suite أو tcpdump)
    ويستخرج:
    - النطاقات وعناوين IP المتصل بها
    - API endpoints
    - Cookies و Headers حساسة
    - طلبات غير مشفرة (HTTP cleartext)
    - خدمات سحابية مستخدمة
    """

    # تصنيف النطاقات
    CLOUD_PATTERNS = {
        "google_firebase": [r".*\.firebaseio\.com", r".*\.firebasedatabase\.com"],
        "google_cloud_storage": [r"storage\.googleapis\.com", r".*\.storage\.googleapis\.com"],
        "aws_s3": [r".*\.s3\..*\.amazonaws\.com", r"s3\.amazonaws\.com"],
        "aws_cloudfront": [r".*\.cloudfront\.net"],
        "azure": [r".*\.blob\.core\.windows\.net", r".*\.azurewebsites\.net"],
        "google_analytics": [r"google-analytics\.com", r"ssl-google-analytics\.com"],
        "firebase_analytics": [r"app-measurement\.com"],
        "facebook": [r"graph\.facebook\.com", r".*\.fb\.com"],
        "amplitude": [r"api\.amplitude\.com"],
        "mixpanel": [r"api\.mixpanel\.com"],
        "sentry": [r".*\.sentry\.io", r".*\.ingest\.sentry\.io"],
        "push_notifications": [r"fcm\.googleapis\.com", r"fcm\.firebase\.com"],
    }

    def __init__(self):
        self._tshark = shutil.which("tshark") is not None
        self._pyshark = None
        if not self._tshark:
            try:
                import pyshark
                self._pyshark = pyshark
            except ImportError:
                pass

    def is_available(self) -> bool:
        return self._tshark or self._pyshark is not None

    def analyze_pcap_tshark(self, pcap_path: str) -> Dict[str, Any]:
        """
        تحليل ملف PCAP باستخدام tshark (CLI).
        """
        if not os.path.exists(pcap_path):
            return {"error": f"PCAP file not found: {pcap_path}"}

        if not self._tshark:
            return {"error": "tshark not installed", "hint": "apt install tshark"}

        results = {
            "pcap": pcap_path,
            "domains": set(),
            "ip_addresses": set(),
            "api_endpoints": [],
            "http_requests": [],
            "https_requests": [],
            "cookies": [],
            "user_agents": [],
            "cloud_services": {},
        }

        try:
            # استخراج جميع النطاقات من DNS queries
            dns_result = subprocess.run(
                [
                    "tshark", "-r", pcap_path, "-Y", "dns.qry.name",
                    "-T", "fields", "-e", "dns.qry.name",
                ],
                capture_output=True, text=True, timeout=60,
            )
            for line in dns_result.stdout.strip().split("\n"):
                domain = line.strip()
                if domain:
                    results["domains"].add(domain)

            # استخراج عناوين IP من HTTP host headers
            http_result = subprocess.run(
                [
                    "tshark", "-r", pcap_path, "-Y", "http.host",
                    "-T", "fields", "-e", "http.host", "-e", "http.request.uri",
                    "-e", "http.request.method",
                ],
                capture_output=True, text=True, timeout=60,
            )
            for line in http_result.stdout.strip().split("\n"):
                parts = line.split("\t")
                if len(parts) >= 2:
                    host = parts[0].strip()
                    uri = parts[1].strip() if len(parts) > 1 else ""
                    method = parts[2].strip() if len(parts) > 2 else "GET"
                    if host:
                        endpoint = f"http://{host}{uri}"
                        results["api_endpoints"].append({
                            "url": endpoint,
                            "method": method,
                            "protocol": "http",
                        })
                        results["http_requests"].append(endpoint)
                        results["domains"].add(host)

            # استخراج HTTPS (SNI - Server Name Indication)
            tls_result = subprocess.run(
                [
                    "tshark", "-r", pcap_path, "-Y", "tls.handshake.extensions_server_name",
                    "-T", "fields", "-e", "tls.handshake.extensions_server_name",
                ],
                capture_output=True, text=True, timeout=60,
            )
            for line in tls_result.stdout.strip().split("\n"):
                sni = line.strip()
                if sni:
                    results["domains"].add(sni)
                    results["https_requests"].append(f"https://{sni}")

            # استخراج عناوين IP الوجهة
            ip_result = subprocess.run(
                [
                    "tshark", "-r", pcap_path, "-T", "fields",
                    "-e", "ip.dst", "-Y", "ip",
                ],
                capture_output=True, text=True, timeout=60,
            )
            for line in ip_result.stdout.strip().split("\n"):
                ip = line.strip()
                if ip and ip != "0.0.0.0":
                    results["ip_addresses"].add(ip)

        except subprocess.TimeoutExpired:
            return {"error": "tshark analysis timed out"}
        except Exception as e:
            return {"error": str(e)}

        # تصنيف النطاقات حسب الخدمة السحابية
        import re as re_module
        all_domains = list(results["domains"])
        for service, patterns in self.CLOUD_PATTERNS.items():
            matched = []
            for domain in all_domains:
                for pattern in patterns:
                    if re_module.match(pattern, domain):
                        matched.append(domain)
                        break
            if matched:
                results["cloud_services"][service] = matched

        # تحويل sets إلى lists
        results["domains"] = list(results["domains"])
        results["ip_addresses"] = list(results["ip_addresses"])

        results["summary"] = {
            "total_domains": len(results["domains"]),
            "total_ip_addresses": len(results["ip_addresses"]),
            "total_api_endpoints": len(results["api_endpoints"]),
            "http_requests": len(results["http_requests"]),
            "https_requests": len(results["https_requests"]),
            "cloud_services_detected": list(results["cloud_services"].keys()),
        }

        return results

    def analyze_pcap(self, pcap_path: str) -> Dict[str, Any]:
        """
        تحليل ملف PCAP — يستخدم tshark أولاً (الأسرع).
        """
        if self._tshark:
            return self.analyze_pcap_tshark(pcap_path)
        return {
            "error": "tshark not installed and pyshark not available",
            "hint": "apt install tshark  أو  pip install pyshark",
        }

    def analyze_mitmproxy_log(self, log_path: str) -> Dict[str, Any]:
        """
        تحليل سجل mitmproxy (flow file أو dump).
        """
        if not os.path.exists(log_path):
            return {"error": f"Log file not found: {log_path}"}

        results = {
            "log": log_path,
            "api_endpoints": [],
            "domains": set(),
            "cookies": [],
            "auth_tokens": [],
            "request_headers": [],
        }

        try:
            # محاولة قراءة كـ JSON (إذا كان mitmproxy dump بصيغة JSON)
            with open(log_path, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()

            try:
                data = json.loads(content)
                if isinstance(data, list):
                    for entry in data:
                        request = entry.get("request", {})
                        url = request.get("url", request.get("pretty_url", ""))
                        if url:
                            from urllib.parse import urlparse
                            parsed = urlparse(url)
                            domain = parsed.netloc
                            results["domains"].add(domain)
                            results["api_endpoints"].append({
                                "url": url,
                                "method": request.get("method", "GET"),
                                "protocol": parsed.scheme,
                            })
                            # استخراج cookies و auth headers
                            headers = request.get("headers", {})
                            for h_name, h_value in headers.items():
                                if h_name.lower() == "cookie":
                                    results["cookies"].append(h_value)
                                elif h_name.lower() in ("authorization", "x-api-key", "x-auth-token"):
                                    results["auth_tokens"].append({
                                        "header": h_name,
                                        "value": h_value[:50] + "..." if len(h_value) > 50 else h_value,
                                    })
            except json.JSONDecodeError:
                # محاولة استخراج URLs من النص الخام
                import re as re_module
                url_pattern = re_module.compile(r'https?://[^\s"\'<>]+')
                for match in url_pattern.finditer(content):
                    url = match.group()
                    from urllib.parse import urlparse
                    parsed = urlparse(url)
                    results["domains"].add(parsed.netloc)
                    results["api_endpoints"].append({
                        "url": url,
                        "method": "unknown",
                        "protocol": parsed.scheme,
                    })
        except Exception as e:
            return {"error": str(e)}

        results["domains"] = list(results["domains"])
        results["summary"] = {
            "total_domains": len(results["domains"]),
            "total_api_endpoints": len(results["api_endpoints"]),
            "cookies_found": len(results["cookies"]),
            "auth_tokens_found": len(results["auth_tokens"]),
        }

        return results


# ============================================================
# Frida Helper — تجاوز الحماية والاستخراج الديناميكي
# ============================================================

class FridaHelper:
    """
    مساعد Frida لتنفيذ سكريبتات على تطبيقات أندرويد جارية.

    يوفر:
    - تجاوز SSL pinning
    - استخراج التوكنات من الذاكرة
    - تعطيل root detection
    - تجاوز SafetyNet
    - حقن كود مخصص

    تتطلب:
    - frida CLI مثبت: pip install frida-tools
    - frida-server مثبت على المحاكي/الجهاز
    - ADB متصل
    """

    # سكريبتات Frida الجاهزة
    SSL_PINNING_BYPASS_SCRIPT = """
// SSL Pinning Bypass — تجاوز تثبيت الشهادات
Java.perform(function() {
    console.log('[*] SSL Pinning Bypass script loaded');

    // تجاوز TrustManager
    var TrustManager = Java.use('javax.net.ssl.X509TrustManager');
    var SSLContext = Java.use('javax.net.ssl.SSLContext');

    var TrustManagerImpl = Java.registerClass({
        name: 'org.manus.TrustManager',
        implements: [TrustManager],
        methods: {
            checkClientTrusted: function(chain, authType) {},
            checkServerTrusted: function(chain, authType) {},
            getAcceptedIssuers: function() {
                return [];
            }
        }
    });

    SSLContext.init.overload(
        '[Ljavax.net.ssl.KeyManager;',
        '[Ljavax.net.ssl.TrustManager;',
        'java.security.SecureRandom'
    ).implementation = function(keyManager, trustManager, secureRandom) {
        console.log('[*] SSLContext.init intercepted — replacing TrustManager');
        this.init(keyManager, [TrustManagerImpl.$new()], secureRandom);
    };

    // تجاوز OkHttp3 CertificatePinning
    try {
        var CertificatePinning = Java.use('okhttp3.CertificatePinner');
        CertificatePinning.check.overload('java.lang.String', 'java.util.List').implementation = function(hostname, peerCertificates) {
            console.log('[*] OkHttp3 CertificatePinning bypassed for: ' + hostname);
        };
    } catch(e) {}

    // تجاوز TrustKit
    try {
        var TrustKit = Java.use('com.datatheorem.android.trustkit.pinning.OkHostnameVerifier');
        TrustKit.verify.overload('java.lang.String', 'javax.net.ssl.SSLSession').implementation = function(hostname, session) {
            return true;
        };
    } catch(e) {}
});
"""

    ROOT_DETECTION_BYPASS_SCRIPT = """
// Root Detection Bypass — تعطيل كشف الروت
Java.perform(function() {
    console.log('[*] Root Detection Bypass script loaded');

    // تعطيل RootBeer
    try {
        var RootBeer = Java.use('com.scottyab.rootbeer.RootBeer');
        RootBeer.isRooted.implementation = function() {
            console.log('[*] RootBeer.isRooted() bypassed');
            return false;
        };
        RootBeer.checkForRootBeer.implementation = function() {
            return false;
        };
    } catch(e) {}

    // تعطيل RootTools
    try {
        var RootTools = Java.use('com.stericson.RootTools.RootTools');
        RootTools.isRootAvailable.implementation = function() {
            return false;
        };
    } catch(e) {}

    // تعطيل فحص /system/xbin/su
    var Runtime = Java.use('java.lang.Runtime');
    Runtime.exec.overload('java.lang.String').implementation = function(cmd) {
        if (cmd.indexOf('su') !== -1 || cmd.indexOf('which') !== -1) {
            console.log('[*] Blocked command: ' + cmd);
            throw Java.use('java.io.IOException').$new('blocked');
        }
        return this.exec(cmd);
    };
});
"""

    TOKEN_EXTRACTION_SCRIPT = """
// Token Extraction — استخراج التوكنات والجلسات
Java.perform(function() {
    console.log('[*] Token Extraction script loaded');

    // استخراج من SharedPreferences
    var SharedPreferencesImpl = Java.use('android.app.SharedPreferencesImpl');
    SharedPreferencesImpl.getString.implementation = function(key, defValue) {
        var value = this.getString(key, defValue);
        if (key && key.toLowerCase().match(/token|auth|session|jwt|bearer|secret|api_key|apikey|password|credential/)) {
            console.log('[*] SharedPreferences key=' + key + ' value=' + value);
        }
        return value;
    };

    // استخراج من HashMap (مثل Authorization headers)
    var HashMap = Java.use('java.util.HashMap');
    HashMap.put.implementation = function(key, value) {
        if (key) {
            var keyStr = key.toString();
            if (keyStr.toLowerCase().match(/authorization|token|auth|x-api-key|cookie|session/)) {
                console.log('[*] HashMap key=' + keyStr + ' value=' + value);
            }
        }
        return this.put(key, value);
    };

    // استخراج من OkHttp Request headers
    try {
        var Request = Java.use('okhttp3.Request');
        var Builder = Java.use('okhttp3.Request$Builder');
        Builder.addHeader.implementation = function(name, value) {
            if (name && name.toLowerCase().match(/authorization|token|auth|cookie|x-api-key/)) {
                console.log('[*] OkHttp header: ' + name + '=' + value.substring(0, 50));
            }
            return this.addHeader(name, value);
        };
    } catch(e) {}
});
"""

    def __init__(self):
        self._frida = shutil.which("frida") is not None
        self._adb = shutil.which("adb") is not None
        self._frida_server_started = False

    def is_available(self) -> bool:
        return self._frida and self._adb

    def list_processes(self, device_id: str = None) -> Dict[str, Any]:
        """
        سرد العمليات الجارية على الجهاز (لإيجاد عملية التطبيق).
        """
        if not self._frida:
            return {"error": "frida not installed", "hint": "pip install frida-tools"}

        cmd = ["frida-ps"]
        if device_id:
            cmd.extend(["-D", device_id])
        cmd.append("-U")  # USB device

        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            return {
                "output": result.stdout,
                "error": result.stderr,
            }
        except Exception as e:
            return {"error": str(e)}

    def run_script(self, package_name: str, script_content: str, device_id: str = None, timeout: int = 30) -> Dict[str, Any]:
        """
        تشغيل سكريبت Frida على تطبيق محدد.

        package_name: اسم الحزمة (مثل com.example.app)
        script_content: محتوى سكريبت JavaScript
        """
        if not self._frida:
            return {"error": "frida not installed", "hint": "pip install frida-tools"}

        # كتابة السكريبت إلى ملف مؤقت
        with tempfile.NamedTemporaryFile(mode="w", suffix=".js", prefix="frida_script_", delete=False) as f:
            f.write(script_content)
            script_path = f.name

        try:
            # بناء الأمر
            cmd = ["frida"]
            if device_id:
                cmd.extend(["-D", device_id])
            cmd.extend(["-U", "-l", script_path, "--no-pause", "-f", package_name])

            result = subprocess.run(
                cmd, capture_output=True, text=True, timeout=timeout,
            )

            return {
                "package": package_name,
                "script": script_content[:200] + "...",
                "output": result.stdout,
                "error": result.stderr,
            }
        except subprocess.TimeoutExpired:
            return {
                "package": package_name,
                "output": "",
                "error": f"frida script timed out ({timeout}s)",
                "note": "Output may have been captured before timeout",
            }
        except Exception as e:
            return {"error": str(e)}
        finally:
            if os.path.exists(script_path):
                os.unlink(script_path)

    def bypass_ssl_pinning(self, package_name: str, device_id: str = None, timeout: int = 30) -> Dict[str, Any]:
        """
        تجاوز SSL Pinning على تطبيق محدد.
        """
        return self.run_script(package_name, self.SSL_PINNING_BYPASS_SCRIPT, device_id, timeout)

    def bypass_root_detection(self, package_name: str, device_id: str = None, timeout: int = 30) -> Dict[str, Any]:
        """
        تعطيل كشف الروت على تطبيق محدد.
        """
        return self.run_script(package_name, self.ROOT_DETECTION_BYPASS_SCRIPT, device_id, timeout)

    def extract_tokens(self, package_name: str, device_id: str = None, timeout: int = 30) -> Dict[str, Any]:
        """
        استخراج التوكنات والجلسات من تطبيق جاري.
        """
        return self.run_script(package_name, self.TOKEN_EXTRACTION_SCRIPT, device_id, timeout)

    def run_custom_script(self, package_name: str, script_path: str, device_id: str = None, timeout: int = 30) -> Dict[str, Any]:
        """
        تشغيل سكريبت Frida مخصص من ملف.
        """
        if not os.path.exists(script_path):
            return {"error": f"Script file not found: {script_path}"}

        with open(script_path, "r") as f:
            script_content = f.read()

        return self.run_script(package_name, script_content, device_id, timeout)


# ===== واجهة الأدوات لوكيل Manus AI =====

MOBILE_SECURITY_TOOLS = {
    "mobsf_scan_apk": {
        "description": "فحص شامل لتطبيق Android (APK) باستخدام MobSF",
        "function": lambda apk_path, mobsf_url="http://localhost:8000", api_key="": MobSFScanner(mobsf_url, api_key).scan_apk(apk_path),
        "params": {"apk_path": "str - مسار ملف APK", "mobsf_url": "str (اختياري)", "api_key": "str (اختياري)"},
    },
    "mobsf_scan_ipa": {
        "description": "فحص شامل لتطبيق iOS (IPA) باستخدام MobSF",
        "function": lambda ipa_path, mobsf_url="http://localhost:8000", api_key="": MobSFScanner(mobsf_url, api_key).scan_ipa(ipa_path),
        "params": {"ipa_path": "str - مسار ملف IPA", "mobsf_url": "str (اختياري)", "api_key": "str (اختياري)"},
    },
    "android_analyze_manifest": {
        "description": "تحليل AndroidManifest.xml من APK للأذونات والمكونات الخطرة",
        "function": lambda apk_path: AndroidStaticAnalyzer().analyze_manifest(apk_path),
        "params": {"apk_path": "str"},
    },
    "android_decompile": {
        "description": "فك تجميع APK إلى كود Java قابل للقراءة",
        "function": lambda apk_path, output_dir=None: AndroidStaticAnalyzer().decompile_apk(apk_path, output_dir),
        "params": {"apk_path": "str", "output_dir": "str (اختياري)"},
    },
    "android_extract_urls": {
        "description": "استخراج URLs ومفاتيح API من APK",
        "function": lambda apk_path: AndroidStaticAnalyzer().extract_urls_apis(apk_path),
        "params": {"apk_path": "str"},
    },
    "android_full_analysis": {
        "description": "تحليل شامل لتطبيق Android (manifest + URLs + فك التجميع)",
        "function": lambda apk_path: AndroidStaticAnalyzer().analyze_apk(apk_path),
        "params": {"apk_path": "str"},
    },
    # ===== أدوات المرحلة 1: استخراج الأسرار والبيانات الحساسة (APKLeaks) =====
    "apkleaks_scan": {
        "description": "استخراج الأسرار والبيانات الحساسة من APK (API keys, tokens, JWT, cloud credentials) باستخدام APKLeaks",
        "function": lambda apk_path: APKLeaksScanner().scan(apk_path),
        "params": {"apk_path": "str - مسار ملف APK"},
    },
    "apkleaks_scan_cli": {
        "description": "استخراج الأسرار باستخدام أداة APKLeaks CLI (يتطلب تثبيت apkleaks)",
        "function": lambda apk_path, output_json=None: APKLeaksScanner().scan_with_apkleaks(apk_path, output_json),
        "params": {"apk_path": "str", "output_json": "str (اختياري) - مسار ملف JSON للنتائج"},
    },
    # ===== أدوات المرحلة 2: فحص المكونات المعتمدة (SCA) =====
    "sca_scan": {
        "description": "فحص الثغرات في المكتبات والمكونات المعتمدة (SCA) باستخدام Trivy أو OWASP Dependency-Check",
        "function": lambda target_path: SCAScanner().scan_dependencies(target_path),
        "params": {"target_path": "str - مسار APK أو مجلد المشروع"},
    },
    "sca_scan_trivy": {
        "description": "فحص SCA باستخدام Trivy فقط (أسرع، يكتشف CVEs في المكتبات)",
        "function": lambda target_path: SCAScanner().scan_with_trivy(target_path),
        "params": {"target_path": "str - مسار APK أو ملف"},
    },
    "sca_scan_dependency_check": {
        "description": "فحص SCA باستخدام OWASP Dependency-Check (شامل، قاعدة بيانات NVD)",
        "function": lambda target_path, project_name="android_app": SCAScanner().scan_with_dependency_check(target_path, project_name),
        "params": {"target_path": "str", "project_name": "str (اختياري)"},
    },
    # ===== أدوات المرحلة 3: الاختبار الديناميكي (Drozer - DAST) =====
    "drozer_scan": {
        "description": "فحص ديناميكي شامل لمكونات Android المُصدّرة باستخدام Drozer (activities, services, providers)",
        "function": lambda package_name: DrozerScanner().scan_package(package_name),
        "params": {"package_name": "str - اسم حزمة التطبيق (مثل com.example.app)"},
    },
    "drozer_attack_surface": {
        "description": "الحصول على سطح الهجوم للمكونات المُصدّرة في تطبيق Android",
        "function": lambda package_name: DrozerScanner().get_attack_surface(package_name),
        "params": {"package_name": "str"},
    },
    "drozer_test_providers": {
        "description": "اختبار Content Providers المُصدّرة للتسريبات وحقن SQL",
        "function": lambda package_name: DrozerScanner().test_content_providers(package_name),
        "params": {"package_name": "str"},
    },
    "drozer_test_sql_injection": {
        "description": "اختبار حقن SQL في Content Provider محدد",
        "function": lambda package_name, provider_uri: DrozerScanner().test_sql_injection(package_name, provider_uri),
        "params": {"package_name": "str", "provider_uri": "str - URI الخاص بالـ Provider"},
    },
    # ===== أدوات المرحلة 3: تحليل حركة الشبكة =====
    "network_traffic_analyze": {
        "description": "تحليل ملف PCAP لاستخراج النطاقات، IPs، نقاط API، وخدمات السحابة",
        "function": lambda pcap_path: NetworkTrafficAnalyzer().analyze_pcap(pcap_path),
        "params": {"pcap_path": "str - مسار ملف PCAP"},
    },
    "network_analyze_mitmproxy": {
        "description": "تحليل سجل mitmproxy لاستخراج طلبات API والترويسات والبيانات الحساسة",
        "function": lambda log_path: NetworkTrafficAnalyzer().analyze_mitmproxy_log(log_path),
        "params": {"log_path": "str - مسار ملف سجل mitmproxy"},
    },
    # ===== أدوات المرحلة 4: الاختبار الديناميكي المتقدم (Frida) =====
    "frida_bypass_ssl": {
        "description": "تجاوز SSL Pinning في تطبيق Android باستخدام Frida (للتقاط حركة الشبكة)",
        "function": lambda package_name, device_id=None, timeout=30: FridaHelper().bypass_ssl_pinning(package_name, device_id, timeout),
        "params": {"package_name": "str", "device_id": "str (اختياري)", "timeout": "int (اختياري)"},
    },
    "frida_bypass_root": {
        "description": "تجاوز كشف الجذر (root detection) في تطبيق Android باستخدام Frida",
        "function": lambda package_name, device_id=None, timeout=30: FridaHelper().bypass_root_detection(package_name, device_id, timeout),
        "params": {"package_name": "str", "device_id": "str (اختياري)", "timeout": "int (اختياري)"},
    },
    "frida_extract_tokens": {
        "description": "استخراج التوكنات (tokens) والبيانات الحساسة من ذاكرة التطبيق باستخدام Frida",
        "function": lambda package_name, device_id=None, timeout=30: FridaHelper().extract_tokens(package_name, device_id, timeout),
        "params": {"package_name": "str", "device_id": "str (اختياري)", "timeout": "int (اختياري)"},
    },
    "frida_run_script": {
        "description": "تشغيل سكريبت Frida مخصص على تطبيق Android (للاختبارات المتقدمة)",
        "function": lambda package_name, script_content, device_id=None, timeout=30: FridaHelper().run_script(package_name, script_content, device_id, timeout),
        "params": {"package_name": "str", "script_content": "str - محتوى سكريبت Frida (JavaScript)", "device_id": "str (اختياري)", "timeout": "int (اختياري)"},
    },
    "frida_list_processes": {
        "description": "عرض العمليات الجارية على الجهاز (لتحديد التطبيق المستهدف في Frida)",
        "function": lambda device_id=None: FridaHelper().list_processes(device_id),
        "params": {"device_id": "str (اختياري)"},
    },
}


def get_mobile_security_tool_descriptions() -> str:
    """يولّد وصف جميع أدوات فحص الهاتف المتاحة."""
    lines = ["== أدوات فحص تطبيقات الهاتف =="]
    for name, info in MOBILE_SECURITY_TOOLS.items():
        lines.append(f"- {name}: {info['description']}")
        for pname, pdesc in info.get("params", {}).items():
            lines.append(f"    {pname}: {pdesc}")
    return "\n".join(lines)


def execute_mobile_security_tool(tool_name: str, **kwargs) -> Dict[str, Any]:
    """ينفذ أداة فحص هاتف بالاسم المحدد."""
    if tool_name not in MOBILE_SECURITY_TOOLS:
        return {"error": f"Unknown mobile security tool: {tool_name}. Available: {list(MOBILE_SECURITY_TOOLS.keys())}"}
    try:
        tool = MOBILE_SECURITY_TOOLS[tool_name]
        result = tool["function"](**kwargs)
        return {"success": True, "tool": tool_name, "result": result}
    except Exception as e:
        return {"success": False, "tool": tool_name, "error": str(e)}
