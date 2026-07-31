"""
أدوات فحص أمان APIs لوكيل Manus AI
API Security Testing Tools for Manus AI Agent

هذا الملف يحتوي على أدوات فحص أمان واجهات برمجة التطبيقات (APIs):
- OWASP ZAP: فحص شامل للثغرات (XSS, SQLi, IDOR, إلخ)
- Akto: فحص APIs آلياً (API security testing)
- SQLMap: اختبار حقن SQL في نقاط API
- Nuclei: فحص الثغرات باستخدام قوالب
- curl-based API tester: اختبار يدوي لنقاط API

تتكامل مع أدوات CLI و Python libraries.
"""

import os
import re
import json
import time
import subprocess
import shutil
import urllib.parse
from typing import Dict, List, Optional, Any


class ZAPAPIScanner:
    """
    فحص أمان APIs باستخدام OWASP ZAP (Zed Attack Proxy).

    يدعم وضعين:
    1. CLI mode: استخدام zap-cli أو zap.sh
    2. API mode: استخدام ZAP REST API (مناسب للاستخدام داخل Docker)
    """

    def __init__(self, zap_url: str = "http://localhost:8080", api_key: str = ""):
        self.zap_url = zap_url
        self.api_key = api_key
        self._zap_cli = shutil.which("zap-cli") or shutil.which("zap.sh")
        self._requests_available = self._check_requests()

    def _check_requests(self) -> bool:
        """يتحقق من توفر مكتبة requests."""
        try:
            import requests
            return True
        except ImportError:
            return False

    def is_available(self) -> bool:
        """يتحقق من توفر ZAP (CLI أو API)."""
        return self._zap_cli is not None or self._requests_available

    def _api_request(self, endpoint: str, params: Dict = None) -> Dict[str, Any]:
        """يرسل طلب إلى ZAP REST API."""
        try:
            import requests as req
            url = f"{self.zap_url}/JSON/{endpoint}"
            all_params = {"apikey": self.api_key}
            if params:
                all_params.update(params)
            resp = req.get(url, params=all_params, timeout=30)
            return resp.json() if resp.status_code == 200 else {"error": f"HTTP {resp.status_code}: {resp.text}"}
        except Exception as e:
            return {"error": str(e)}

    def spider_url(self, target_url: str, max_depth: int = 5) -> Dict[str, Any]:
        """
        يشغّل ZAP Spider لاستكشاف نقاط API من الموقع المستهدف.
       Spider يتبع الروابط ويكتشف نقاط API تلقائياً.
        """
        if self._requests_available:
            # استخدام ZAP REST API
            result = self._api_request("spider/action/scan/", {"url": target_url, "maxDepth": str(max_depth)})
            if "scanId" in result:
                scan_id = result["scanId"]
                # انتظار اكتمال الزحف
                for _ in range(60):
                    time.sleep(5)
                    status = self._api_request("spider/view/status/", {"scanId": str(scan_id)})
                    if status.get("status") == "100":
                        break
                results = self._api_request("spider/view/results/", {"scanId": str(scan_id)})
                return {"success": True, "urls_found": results.get("results", []), "scan_id": scan_id}
            return {"success": False, "error": "Failed to start spider", "detail": result}
        elif self._zap_cli:
            # استخدام CLI
            cmd = [self._zap_cli, "spider", "-d", str(max_depth), target_url]
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            return {"success": proc.returncode == 0, "output": proc.stdout, "error": proc.stderr}
        return {"error": "ZAP not available (neither CLI nor API)"}

    def active_scan(self, target_url: str) -> Dict[str, Any]:
        """
        يشغّل فحص ZAP النشط (Active Scan) لاكتشاف الثغرات.
        يختبر XSS, SQLi, Path Traversal, Command Injection, إلخ.
        """
        if self._requests_available:
            result = self._api_request("ascan/action/scan/", {"url": target_url})
            if "scanId" in result:
                scan_id = result["scanId"]
                # انتظار اكتمال الفحص
                for _ in range(120):
                    time.sleep(5)
                    status = self._api_request("ascan/view/status/", {"scanId": str(scan_id)})
                    if status.get("status") == "100":
                        break
                alerts = self._api_request("core/view/alerts/", {"baseurl": target_url})
                return {
                    "success": True,
                    "scan_id": scan_id,
                    "alerts": self._format_alerts(alerts.get("alerts", [])),
                }
            return {"success": False, "error": "Failed to start active scan", "detail": result}
        elif self._zap_cli:
            cmd = [self._zap_cli, "active-scan", target_url]
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
            return {"success": proc.returncode == 0, "output": proc.stdout, "error": proc.stderr}
        return {"error": "ZAP not available"}

    def _format_alerts(self, raw_alerts: List) -> List[Dict[str, Any]]:
        """ينسّق تنبيهات ZAP إلى هيكل موحد."""
        formatted = []
        for alert in raw_alerts:
            formatted.append({
                "plugin_id": alert.get("pluginid", ""),
                "alert_ref": alert.get("alertRef", ""),
                "alert": alert.get("alert", ""),
                "name": alert.get("alert", ""),
                "risk": alert.get("risk", "Unknown"),
                "confidence": alert.get("confidence", "Unknown"),
                "url": alert.get("url", ""),
                "method": alert.get("method", ""),
                "param": alert.get("param", ""),
                "attack": alert.get("attack", ""),
                "evidence": alert.get("evidence", ""),
                "description": alert.get("description", ""),
                "solution": alert.get("solution", ""),
                "cweid": alert.get("cweid", ""),
                "wascid": alert.get("wascid", ""),
            })
        return formatted

    def get_alerts(self, base_url: str = "") -> Dict[str, Any]:
        """يجلب جميع تنبيهات ZAP."""
        if self._requests_available:
            alerts = self._api_request("core/view/alerts/", {"baseurl": base_url} if base_url else {})
            return {
                "success": True,
                "alerts": self._format_alerts(alerts.get("alerts", [])),
                "alert_count": len(alerts.get("alerts", [])),
            }
        return {"error": "ZAP API not available"}

    def scan_api(self, target_url: str, max_depth: int = 5) -> Dict[str, Any]:
        """
        فحص شامل لـ API: Spider → Active Scan → جمع التنبيهات.
        هذه هي الدالة الرئيسية التي يستدعيها الوكيل.
        """
        results = {"target": target_url, "stages": {}}

        # المرحلة 1: Spider (استكشاف نقاط API)
        spider_result = self.spider_url(target_url, max_depth)
        results["stages"]["spider"] = spider_result
        if not spider_result.get("success", False) and "error" in spider_result:
            results["success"] = False
            results["error"] = f"Spider failed: {spider_result.get('error')}"
            return results

        # المرحلة 2: Active Scan (فحص الثغرات)
        ascan_result = self.active_scan(target_url)
        results["stages"]["active_scan"] = ascan_result

        # المرحلة 3: جمع التنبيهات
        alerts_result = self.get_alerts(target_url)
        results["stages"]["alerts"] = alerts_result

        # تلخيص الثغرات حسب الخطورة
        if "alerts" in alerts_result:
            risk_summary = {"high": 0, "medium": 0, "low": 0, "informational": 0}
            for alert in alerts_result["alerts"]:
                risk = alert.get("risk", "Informational").lower()
                if risk in risk_summary:
                    risk_summary[risk] += 1
                else:
                    risk_summary[risk] = risk_summary.get(risk, 0) + 1
            results["risk_summary"] = risk_summary
            results["total_alerts"] = alerts_result.get("alert_count", 0)

        results["success"] = True
        return results


class AktoAPIScanner:
    """
    فحص أمان APIs باستخدام Akto (أداة مفتوحة المصدر لاختبار أمان APIs).

    Akto يحلل حركة مرور API ويكتشف:
    - Broken Authentication
    - Broken Object Level Authorization (BOL)
    - Excessive Data Exposure
    - Mass Assignment
    - SSRF
    - API Key Leakage
    """

    def __init__(self, akto_url: str = "http://localhost:3000"):
        self.akto_url = akto_url
        self._akto_cli = shutil.which("akto")
        self._requests_available = self._check_requests()

    def _check_requests(self) -> bool:
        try:
            import requests
            return True
        except ImportError:
            return False

    def is_available(self) -> bool:
        return self._akto_cli is not None or self._requests_available

    def import_traffic(self, pcap_path: str) -> Dict[str, Any]:
        """
        يستورد حركة مرور API من ملف PCAP أو HAR إلى Akto.
        Akto يحلل هذه الحركة لاكتشاف نقاط API.
        """
        if self._requests_available:
            try:
                import requests as req
                with open(pcap_path, "rb") as f:
                    resp = req.post(
                        f"{self.akto_url}/api/import",
                        files={"file": f},
                        timeout=120
                    )
                if resp.status_code == 200:
                    return {"success": True, "import_id": resp.json().get("importId", "")}
                return {"success": False, "error": f"HTTP {resp.status_code}"}
            except Exception as e:
                return {"error": str(e)}
        elif self._akto_cli:
            cmd = [self._akto_cli, "import", "--file", pcap_path]
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
            return {"success": proc.returncode == 0, "output": proc.stdout}
        return {"error": "Akto not available"}

    def run_tests(self, collection_name: str = None) -> Dict[str, Any]:
        """
        يشغّل اختبارات أمان Akto على نقاط API المكتشفة.
        يختبر: Broken Auth, BOLA, SSRF, Data Exposure, إلخ.
        """
        if self._requests_available:
            try:
                import requests as req
                resp = req.post(
                    f"{self.akto_url}/api/startTesting",
                    json={"collectionName": collection_name},
                    timeout=300
                )
                if resp.status_code == 200:
                    data = resp.json()
                    return {
                        "success": True,
                        "test_results": data.get("results", []),
                        "vulnerabilities": self._format_akto_vulns(data.get("results", [])),
                    }
                return {"success": False, "error": f"HTTP {resp.status_code}"}
            except Exception as e:
                return {"error": str(e)}
        elif self._akto_cli:
            cmd = [self._akto_cli, "test", "--run"]
            if collection_name:
                cmd.extend(["--collection", collection_name])
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            return {"success": proc.returncode == 0, "output": proc.stdout}
        return {"error": "Akto not available"}

    def _format_akto_vulns(self, raw_results: List) -> List[Dict[str, Any]]:
        """ينسّق نتائج Akto إلى هيكل موحد."""
        formatted = []
        for result in raw_results:
            formatted.append({
                "test_name": result.get("testName", ""),
                "severity": result.get("severity", "Unknown"),
                "url": result.get("url", ""),
                "method": result.get("method", ""),
                "payload": result.get("payload", ""),
                "description": result.get("description", ""),
                "evidence": result.get("evidence", ""),
                "vulnerable": result.get("vulnerable", False),
            })
        return [v for v in formatted if v.get("vulnerable")]

    def scan_from_pcap(self, pcap_path: str) -> Dict[str, Any]:
        """
        فحص شامل من ملف PCAP: استيراد الحركة → تشغيل الاختبارات.
        """
        results = {"pcap_path": pcap_path, "stages": {}}

        import_result = self.import_traffic(pcap_path)
        results["stages"]["import"] = import_result
        if not import_result.get("success", False) and "error" in import_result:
            results["success"] = False
            results["error"] = f"Import failed: {import_result.get('error')}"
            return results

        test_result = self.run_tests()
        results["stages"]["tests"] = test_result

        if "vulnerabilities" in test_result:
            results["vulnerabilities"] = test_result["vulnerabilities"]
            results["vuln_count"] = len(test_result["vulnerabilities"])

        results["success"] = True
        return results


class SQLMapAPIScanner:
    """
    اختبار حقن SQL في نقاط API باستخدام SQLMap.

    يستخدم SQLMap CLI لاختبار:
    - SQL Injection (Boolean-based, Time-based, Error-based, UNION-based)
    - يدعم GET و POST و JSON payloads
    - يدعم Authentication headers (Bearer token, cookies)
    """

    def __init__(self):
        self._sqlmap = shutil.which("sqlmap")

    def is_available(self) -> bool:
        return self._sqlmap is not None

    def _build_command(self, url: str, method: str = "GET", data: str = None,
                       headers: Dict = None, cookies: str = None,
                       level: int = 3, risk: int = 2) -> List[str]:
        """يبني أمر SQLMap المناسب."""
        cmd = [self._sqlmap, "-u", url, "--batch", "--level", str(level), "--risk", str(risk)]

        if method.upper() == "POST" and data:
            cmd.extend(["--method", "POST", "--data", data])
        elif method.upper() == "PUT" and data:
            cmd.extend(["--method", "PUT", "--data", data])

        if headers:
            for key, value in headers.items():
                cmd.extend(["--header", f"{key}: {value}"])

        if cookies:
            cmd.extend(["--cookie", cookies])

        return cmd

    def test_url(self, url: str, method: str = "GET", data: str = None,
                 headers: Dict = None, cookies: str = None,
                 level: int = 3, risk: int = 2) -> Dict[str, Any]:
        """
        يختبر نقطة API واحدة لحقن SQL.
        """
        if not self._sqlmap:
            return {"error": "sqlmap not installed. Install with: pip install sqlmap"}

        cmd = self._build_command(url, method, data, headers, cookies, level, risk)
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=600)

        output = proc.stdout + proc.stderr
        result = {
            "url": url,
            "method": method,
            "output": output,
            "vulnerable": False,
            "injection_points": [],
        }

        # تحليل مخرجات SQLMap
        if "is vulnerable" in output.lower() or "injection" in output.lower():
            result["vulnerable"] = True
            # استخراج نقاط الحقن
            for line in output.split("\n"):
                if "Parameter:" in line or "injectable" in line.lower():
                    result["injection_points"].append(line.strip())

        # استخراج نوع قاعدة البيانات
        db_match = re.search(r"back-end DBMS:\s*(.+)", output)
        if db_match:
            result["dbms"] = db_match.group(1).strip()

        # استخراج اسم قاعدة البيانات
        db_name_match = re.search(r"available databases\s*\[.*?\]:\s*\[?'([^']+)'", output)
        if db_name_match:
            result["database_name"] = db_name_match.group(1)

        result["success"] = proc.returncode == 0
        return result

    def test_api_endpoints(self, endpoints: List[Dict[str, Any]],
                           auth_token: str = None) -> Dict[str, Any]:
        """
        يختبر قائمة من نقاط API لحقن SQL.
        كل نقطة يجب أن تحتوي على: url, method, (optional) data, params.
        """
        results = {
            "total_endpoints": len(endpoints),
            "tested": 0,
            "vulnerable_endpoints": [],
            "errors": [],
        }

        headers = {}
        if auth_token:
            headers["Authorization"] = f"Bearer {auth_token}"

        for ep in endpoints:
            url = ep.get("url", "")
            method = ep.get("method", "GET")
            data = ep.get("data")
            params = ep.get("params", {})

            # بناء URL مع المعاملات
            if params and method.upper() == "GET":
                query_string = urllib.parse.urlencode(params)
                url = f"{url}?{query_string}" if "?" not in url else f"{url}&{query_string}"
            elif params and method.upper() in ("POST", "PUT"):
                data = json.dumps(params) if not data else data

            try:
                result = self.test_url(url, method, data, headers)
                results["tested"] += 1
                if result.get("vulnerable"):
                    results["vulnerable_endpoints"].append({
                        "url": url,
                        "method": method,
                        "injection_points": result.get("injection_points", []),
                        "dbms": result.get("dbms", ""),
                    })
            except Exception as e:
                results["errors"].append({"url": url, "error": str(e)})

        results["success"] = True
        results["vuln_count"] = len(results["vulnerable_endpoints"])
        return results


class NucleiAPIScanner:
    """
    فحص أمان APIs باستخدام Nuclei (ProjectDiscovery).

    يستخدم قوالب YAML لاختبار:
    - CVEs معروفة
    - Misconfigurations
    - Default credentials
    - Information disclosure
    - API-specific templates
    """

    def __init__(self):
        self._nuclei = shutil.which("nuclei")

    def is_available(self) -> bool:
        return self._nuclei is not None

    def scan_url(self, target_url: str, templates: str = None,
                 severity: str = None, tags: str = None) -> Dict[str, Any]:
        """
        يفحص URL باستخدام قوالب Nuclei.
        يمكن تصفية النتائج حسب الخطورة (severity) أو الوسوم (tags).
        """
        if not self._nuclei:
            return {"error": "nuclei not installed. Install from: https://github.com/projectdiscovery/nuclei"}

        cmd = [self._nuclei, "-u", target_url, "-json", "-silent"]

        if templates:
            cmd.extend(["-t", templates])
        if severity:
            cmd.extend(["-severity", severity])
        if tags:
            cmd.extend(["-tags", tags])

        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300)

        findings = []
        for line in proc.stdout.strip().split("\n"):
            if line:
                try:
                    finding = json.loads(line)
                    findings.append({
                        "template_id": finding.get("template-id", ""),
                        "name": finding.get("info", {}).get("name", ""),
                        "severity": finding.get("info", {}).get("severity", ""),
                        "type": finding.get("type", ""),
                        "matched": finding.get("matched-at", finding.get("matched", "")),
                        "description": finding.get("info", {}).get("description", ""),
                        "tags": finding.get("info", {}).get("tags", []),
                        "reference": finding.get("info", {}).get("reference", []),
                        "curl_command": finding.get("curl-command", ""),
                    })
                except json.JSONDecodeError:
                    continue

        return {
            "success": proc.returncode == 0,
            "target": target_url,
            "findings": findings,
            "finding_count": len(findings),
            "raw_output": proc.stderr if proc.stderr else "",
        }

    def scan_api_endpoints(self, endpoints: List[str], tags: str = "api") -> Dict[str, Any]:
        """
        يفحص قائمة من نقاط API باستخدام Nuclei.
        """
        results = {
            "total_endpoints": len(endpoints),
            "all_findings": [],
            "scanned": 0,
        }

        for url in endpoints:
            result = self.scan_url(url, tags=tags)
            results["scanned"] += 1
            if "findings" in result:
                results["all_findings"].extend(result["findings"])

        # تلخيص حسب الخطورة
        severity_summary = {}
        for finding in results["all_findings"]:
            sev = finding.get("severity", "unknown").lower()
            severity_summary[sev] = severity_summary.get(sev, 0) + 1

        results["severity_summary"] = severity_summary
        results["total_findings"] = len(results["all_findings"])
        results["success"] = True
        return results


class APIFuzzer:
    """
    أداة Fuzzing يدوية لنقاط API باستخدام طلبات HTTP.
    تختبر:
    - Path Traversal في المعاملات
    - IDOR (Insecure Direct Object Reference)
    - Mass Assignment
    - Rate Limiting
    - Authentication bypass
    - Authorization bypass
    """

    def __init__(self):
        self._requests_available = self._check_requests()

    def _check_requests(self) -> bool:
        try:
            import requests
            return True
        except ImportError:
            return False

    def is_available(self) -> bool:
        return self._requests_available

    def test_idor(self, base_url: str, endpoint_pattern: str,
                  id_range: range, auth_token: str = None,
                  method: str = "GET") -> Dict[str, Any]:
        """
        يختبر IDOR (Insecure Direct Object Reference) في نقطة API.
        endpoint_pattern يجب أن يحتوي على {id} للاستبدال.
        مثال: "/api/users/{id}/profile"
        """
        if not self._requests_available:
            return {"error": "requests library not available"}

        import requests as req

        headers = {}
        if auth_token:
            headers["Authorization"] = f"Bearer {auth_token}"

        results = []
        for obj_id in id_range:
            url = base_url + endpoint_pattern.replace("{id}", str(obj_id))
            try:
                resp = req.request(method, url, headers=headers, timeout=10)
                results.append({
                    "id": obj_id,
                    "status_code": resp.status_code,
                    "content_length": len(resp.content),
                    "url": url,
                    "accessible": resp.status_code == 200,
                })
            except Exception as e:
                results.append({"id": obj_id, "error": str(e)})

        # تحليل النتائج للكشف عن IDOR
        accessible = [r for r in results if r.get("accessible")]
        distinct_sizes = set(r.get("content_length", 0) for r in accessible if r.get("content_length", 0) > 0)

        idor_detected = len(accessible) > 1 and len(distinct_sizes) > 1

        return {
            "success": True,
            "total_tested": len(results),
            "accessible_count": len(accessible),
            "distinct_response_sizes": len(distinct_sizes),
            "idor_detected": idor_detected,
            "accessible_ids": [r["id"] for r in accessible],
            "results": results,
        }

    def test_mass_assignment(self, url: str, method: str = "PUT",
                             base_data: Dict = None, extra_fields: Dict = None,
                             auth_token: str = None) -> Dict[str, Any]:
        """
        يختبر Mass Assignment بإضافة حقول إدارية إلى الطلب.
        مثال: إضافة {"role": "admin"} أو {"is_admin": true} للطلب.
        """
        if not self._requests_available:
            return {"error": "requests library not available"}

        import requests as req

        headers = {"Content-Type": "application/json"}
        if auth_token:
            headers["Authorization"] = f"Bearer {auth_token}"

        # الطلب الأساسي (بدون حقول إضافية)
        base_response = req.request(method, url, json=base_data, headers=headers, timeout=10)
        base_status = base_response.status_code
        base_body = base_response.json() if base_response.headers.get("content-type", "").startswith("application/json") else base_response.text

        # الطلب مع الحقول الإضافية
        modified_data = {**(base_data or {}), **(extra_fields or {})}
        modified_response = req.request(method, url, json=modified_data, headers=headers, timeout=10)
        modified_status = modified_response.status_code
        modified_body = modified_response.json() if modified_response.headers.get("content-type", "").startswith("application/json") else modified_response.text

        # التحقق من نجاح Mass Assignment
        mass_assignment_detected = False
        if modified_status == 200 and isinstance(modified_body, dict):
            for field in (extra_fields or {}):
                if field in modified_body:
                    mass_assignment_detected = True
                    break

        return {
            "success": True,
            "url": url,
            "method": method,
            "base_status": base_status,
            "modified_status": modified_status,
            "mass_assignment_detected": mass_assignment_detected,
            "base_response": str(base_body)[:500],
            "modified_response": str(modified_body)[:500],
            "extra_fields_tested": list((extra_fields or {}).keys()),
        }

    def test_auth_bypass(self, url: str, method: str = "GET") -> Dict[str, Any]:
        """
        يختبر تجاوز المصادقة بالوصول إلى نقطة API بدون token.
        إذا نجح الطلب (200) بدون مصادقة، فهناك ثغرة.
        """
        if not self._requests_available:
            return {"error": "requests library not available"}

        import requests as req

        # طلب بدون أي مصادقة
        no_auth_resp = req.request(method, url, timeout=10)
        # طلب بـ token وهمي
        fake_token_resp = req.request(method, url, headers={"Authorization": "Bearer fake_token_123"}, timeout=10)

        auth_bypass = no_auth_resp.status_code == 200
        fake_token_accepted = fake_token_resp.status_code == 200

        return {
            "success": True,
            "url": url,
            "no_auth_status": no_auth_resp.status_code,
            "fake_token_status": fake_token_resp.status_code,
            "auth_bypass_detected": auth_bypass,
            "fake_token_accepted": fake_token_accepted,
            "vulnerability": "Authentication bypass" if auth_bypass else None,
        }

    def test_rate_limiting(self, url: str, method: str = "GET",
                           num_requests: int = 50, auth_token: str = None) -> Dict[str, Any]:
        """
        يختبر Rate Limiting بإرسال عدد كبير من الطلبات المتتابعة.
        إذا لم يتم حظر الطلبات، فهناك ثغرة (No Rate Limiting).
        """
        if not self._requests_available:
            return {"error": "requests library not available"}

        import requests as req

        headers = {}
        if auth_token:
            headers["Authorization"] = f"Bearer {auth_token}"

        status_codes = []
        for i in range(num_requests):
            try:
                resp = req.request(method, url, headers=headers, timeout=10)
                status_codes.append(resp.status_code)
                if resp.status_code == 429:
                    break  # تم تطبيق Rate Limiting
            except Exception:
                status_codes.append(0)

        rate_limited = 429 in status_codes
        successful_requests = sum(1 for sc in status_codes if sc == 200)

        return {
            "success": True,
            "url": url,
            "total_requests": len(status_codes),
            "successful_requests": successful_requests,
            "rate_limited": rate_limited,
            "rate_limiting_detected": not rate_limited,
            "status_codes": status_codes,
            "vulnerability": "No rate limiting" if not rate_limited else None,
        }

    def fuzz_parameter(self, url: str, param_name: str,
                      payloads: List[str], method: str = "GET",
                      auth_token: str = None) -> Dict[str, Any]:
        """
        يختبر معامل API مع سلسلة من الـ payloads (Fuzzing عام).
        يكتشف: Path Traversal, Command Injection, XSS, SSRF, إلخ.
        """
        if not self._requests_available:
            return {"error": "requests library not available"}

        import requests as req

        headers = {}
        if auth_token:
            headers["Authorization"] = f"Bearer {auth_token}"

        results = []
        for payload in payloads:
            try:
                if method.upper() == "GET":
                    resp = req.get(url, params={param_name: payload}, headers=headers, timeout=10)
                else:
                    resp = req.request(method, url, json={param_name: payload}, headers=headers, timeout=10)

                # تحليل الاستجابة
                body = resp.text[:1000] if resp.text else ""
                findings = []

                # كشف Path Traversal
                if "root:" in body or "etc/passwd" in body:
                    findings.append("Path Traversal detected")
                # كشف Command Injection
                if "uid=" in body or "gid=" in body:
                    findings.append("Command Injection detected")
                # كشف XSS
                if payload in body and "<script>" in payload.lower():
                    findings.append("XSS reflected")
                # كشف SSRF
                if resp.status_code == 200 and len(resp.content) > 0:
                    findings.append(f"Response received (status: {resp.status_code}, size: {len(resp.content)})")

                results.append({
                    "payload": payload,
                    "status_code": resp.status_code,
                    "response_length": len(resp.content),
                    "findings": findings,
                    "vulnerable": len(findings) > 0,
                })
            except Exception as e:
                results.append({"payload": payload, "error": str(e), "vulnerable": False})

        vulnerable = [r for r in results if r.get("vulnerable")]
        return {
            "success": True,
            "url": url,
            "param_name": param_name,
            "total_payloads": len(results),
            "vulnerable_payloads": len(vulnerable),
            "results": results,
            "vulnerable": len(vulnerable) > 0,
        }


# ===== واجهة الأدوات لوكيل Manus AI =====

API_SECURITY_TOOLS = {
    # ===== OWASP ZAP =====
    "zap_spider": {
        "description": "استكشاف نقاط API من URL مستهدف باستخدام ZAP Spider",
        "function": lambda target_url, max_depth=5, zap_url="http://localhost:8080", api_key="": ZAPAPIScanner(zap_url, api_key).spider_url(target_url, max_depth),
        "params": {"target_url": "str - URL الموقع المستهدف", "max_depth": "int (اختياري) - أقصى عمق للزحف", "zap_url": "str (اختياري)", "api_key": "str (اختياري)"},
    },
    "zap_active_scan": {
        "description": "فحص ZAP نشط لاكتشاف الثغرات (XSS, SQLi, Path Traversal, إلخ) في نقاط API",
        "function": lambda target_url, zap_url="http://localhost:8080", api_key="": ZAPAPIScanner(zap_url, api_key).active_scan(target_url),
        "params": {"target_url": "str", "zap_url": "str (اختياري)", "api_key": "str (اختياري)"},
    },
    "zap_get_alerts": {
        "description": "جلب جميع تنبيهات ZAP لـ URL محدد",
        "function": lambda base_url="", zap_url="http://localhost:8080", api_key="": ZAPAPIScanner(zap_url, api_key).get_alerts(base_url),
        "params": {"base_url": "str (اختياري)", "zap_url": "str (اختياري)", "api_key": "str (اختياري)"},
    },
    "zap_scan_api": {
        "description": "فحص شامل لـ API باستخدام ZAP (Spider + Active Scan + Alerts)",
        "function": lambda target_url, max_depth=5, zap_url="http://localhost:8080", api_key="": ZAPAPIScanner(zap_url, api_key).scan_api(target_url, max_depth),
        "params": {"target_url": "str", "max_depth": "int (اختياري)", "zap_url": "str (اختياري)", "api_key": "str (اختياري)"},
    },
    # ===== Akto =====
    "akto_import_traffic": {
        "description": "استيراد حركة مرور API من ملف PCAP/HAR إلى Akto",
        "function": lambda file_path, akto_url="http://localhost:3000": AktoAPIScanner(akto_url).import_traffic(file_path),
        "params": {"file_path": "str - مسار ملف PCAP أو HAR", "akto_url": "str (اختياري)"},
    },
    "akto_run_tests": {
        "description": "تشغيل اختبارات أمان Akto على نقاط API المكتشفة (Broken Auth, BOLA, SSRF, إلخ)",
        "function": lambda collection_name=None, akto_url="http://localhost:3000": AktoAPIScanner(akto_url).run_tests(collection_name),
        "params": {"collection_name": "str (اختياري)", "akto_url": "str (اختياري)"},
    },
    "akto_scan_from_pcap": {
        "description": "فحص شامل من PCAP باستخدام Akto (استيراد + اختبارات)",
        "function": lambda pcap_path, akto_url="http://localhost:3000": AktoAPIScanner(akto_url).scan_from_pcap(pcap_path),
        "params": {"pcap_path": "str", "akto_url": "str (اختياري)"},
    },
    # ===== SQLMap =====
    "sqlmap_test_url": {
        "description": "اختبار نقطة API واحدة لحقن SQL باستخدام SQLMap",
        "function": lambda url, method="GET", data=None, headers=None, cookies=None, level=3, risk=2: SQLMapAPIScanner().test_url(url, method, data, headers, cookies, level, risk),
        "params": {"url": "str", "method": "str (اختياري)", "data": "str (اختياري) - بيانات POST/PUT", "headers": "dict (اختياري)", "cookies": "str (اختياري)", "level": "int (اختياري) 1-5", "risk": "int (اختياري) 1-3"},
    },
    "sqlmap_test_endpoints": {
        "description": "اختبار قائمة من نقاط API لحقن SQL دفعة واحدة",
        "function": lambda endpoints, auth_token=None: SQLMapAPIScanner().test_api_endpoints(endpoints, auth_token),
        "params": {"endpoints": "list[dict] - قائمة نقاط API (كل نقطة: url, method, data?, params?)", "auth_token": "str (اختياري) - Bearer token"},
    },
    # ===== Nuclei =====
    "nuclei_scan_url": {
        "description": "فحص URL باستخدام قوالب Nuclei (CVEs, Misconfigurations, Info Disclosure)",
        "function": lambda target_url, templates=None, severity=None, tags=None: NucleiAPIScanner().scan_url(target_url, templates, severity, tags),
        "params": {"target_url": "str", "templates": "str (اختياري) - مسار قوالب", "severity": "str (اختياري) - low,medium,high,critical", "tags": "str (اختياري)"},
    },
    "nuclei_scan_endpoints": {
        "description": "فحص قائمة من نقاط API باستخدام Nuclei",
        "function": lambda endpoints, tags="api": NucleiAPIScanner().scan_api_endpoints(endpoints, tags),
        "params": {"endpoints": "list[str] - قائمة URLs", "tags": "str (اختياري)"},
    },
    # ===== API Fuzzer (يدوي) =====
    "api_test_idor": {
        "description": "اختبار IDOR (Insecure Direct Object Reference) في نقطة API - الوصول لموارد مستخدمين آخرين",
        "function": lambda base_url, endpoint_pattern, id_range, auth_token=None, method="GET": APIFuzzer().test_idor(base_url, endpoint_pattern, id_range, auth_token, method),
        "params": {"base_url": "str", "endpoint_pattern": "str - نمط مع {id} (مثل /api/users/{id}/profile)", "id_range": "range - نطاق المعرفات", "auth_token": "str (اختياري)", "method": "str (اختياري)"},
    },
    "api_test_mass_assignment": {
        "description": "اختبار Mass Assignment - إضافة حقول إدارية للطلب (مثل role=admin)",
        "function": lambda url, method="PUT", base_data=None, extra_fields=None, auth_token=None: APIFuzzer().test_mass_assignment(url, method, base_data, extra_fields, auth_token),
        "params": {"url": "str", "method": "str (اختياري)", "base_data": "dict (اختياري)", "extra_fields": "dict (اختياري) - حقول إضافية للاختبار", "auth_token": "str (اختياري)"},
    },
    "api_test_auth_bypass": {
        "description": "اختبار تجاوز المصادقة - الوصول لنقطة API بدون token",
        "function": lambda url, method="GET": APIFuzzer().test_auth_bypass(url, method),
        "params": {"url": "str", "method": "str (اختياري)"},
    },
    "api_test_rate_limiting": {
        "description": "اختبار Rate Limiting - إرسال عدد كبير من الطلبات للكشف عن غياب الحد الأقصى",
        "function": lambda url, method="GET", num_requests=50, auth_token=None: APIFuzzer().test_rate_limiting(url, method, num_requests, auth_token),
        "params": {"url": "str", "method": "str (اختياري)", "num_requests": "int (اختياري)", "auth_token": "str (اختياري)"},
    },
    "api_fuzz_parameter": {
        "description": "Fuzzing معامل API مع سلسلة payloads (Path Traversal, Command Injection, XSS, SSRF)",
        "function": lambda url, param_name, payloads, method="GET", auth_token=None: APIFuzzer().fuzz_parameter(url, param_name, payloads, method, auth_token),
        "params": {"url": "str", "param_name": "str - اسم المعامل", "payloads": "list[str] - قائمة الـ payloads", "method": "str (اختياري)", "auth_token": "str (اختياري)"},
    },
}


def get_api_security_tool_descriptions() -> str:
    """يولّد وصف جميع أدوات فحص أمان APIs المتاحة."""
    lines = ["== أدوات فحص أمان APIs =="]
    for name, info in API_SECURITY_TOOLS.items():
        lines.append(f"- {name}: {info['description']}")
        for pname, pdesc in info.get("params", {}).items():
            lines.append(f"    {pname}: {pdesc}")
    return "\n".join(lines)


def execute_api_security_tool(tool_name: str, **kwargs) -> Dict[str, Any]:
    """ينفذ أداة فحص أمان API بالاسم المحدد."""
    if tool_name not in API_SECURITY_TOOLS:
        return {"error": f"Unknown API security tool: {tool_name}. Available: {list(API_SECURITY_TOOLS.keys())}"}
    try:
        tool = API_SECURITY_TOOLS[tool_name]
        result = tool["function"](**kwargs)
        return {"success": True, "tool": tool_name, "result": result}
    except Exception as e:
        return {"success": False, "tool": tool_name, "error": str(e)}
