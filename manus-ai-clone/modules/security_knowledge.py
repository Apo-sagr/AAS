# ============================================================
# modules/security_knowledge.py — وحدة المعرفة الأمنية
# ============================================================
"""
وحدة المعرفة الأمنية — قاعدة معرفة متخصصة في الأمن السيبراني
تستخدم ChromaDB لتخزين واسترجاع:
- قواعد CWE و OWASP
- أنماط الثغرات الشائعة
- تقنيات الاستغلال
- إجراءات المعالجة (Remediation)
- أوصاف أدوات الأمن السيبراني
- مراجع MITRE ATT&CK

الاستخدام:
    from modules.security_knowledge import SecurityKnowledgeModule
    knowledge = SecurityKnowledgeModule()
    knowledge.initialize()
    results = knowledge.query("SQL injection prevention")
"""

import logging
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)


# ============================================================
# قاعدة المعرفة الأمنية المدمجة (Embedded Knowledge Base)
# ============================================================

SECURITY_KNOWLEDGE_BASE = [
    # --- OWASP Top 10 ---
    {
        "id": "owasp_a01",
        "category": "OWASP Top 10",
        "title": "A01:2021 — Broken Access Control",
        "content": (
            "Broken Access Control هو تصنيف OWASP الأول. يحدث عندما لا يتم تطبيق قيود "
            "بشكل صحيح على ما يمكن للمستخدمين المصادق عليهم فعله. "
            "أمثلة: تجاوز فحوصات التفويض، الوصول إلى بيانات مستخدم آخر، "
            "تعديل أو حذف بيانات دون صلاحية، الوصول إلى صفحات إدارية دون تسجيل دخول. "
            "الوقاية: تطبيق مبدأ الامتياز الأقل (least privilege)، فحوصات التفويض على الخادم، "
            "استخدام tokens قصيرة العمر، تسجيل العمليات الحساسة."
        ),
        "tags": ["access-control", "authorization", "owasp", "web"],
    },
    {
        "id": "owasp_a02",
        "category": "OWASP Top 10",
        "title": "A02:2021 — Cryptographic Failures",
        "content": (
            "Cryptographic Failures (سابقاً Sensitive Data Exposure) تتعلق بالأعطال "
            "المرتبطة بالتشفير. تشمل: نقل البيانات الحساسة دون تشفير، استخدام خوارزميات "
            "تشفير ضعيفة (MD5, SHA1)، مفاتيح تشفير ثابتة (hardcoded)، أرقام عشوائية غير آمنة. "
            "الوقاية: استخدام TLS 1.2+، خوارزميات قوية (AES-256, SHA-256)، "
            "إدارة المفاتيح بشكل آمن، عدم تخزين البيانات الحساسة دون حاجة."
        ),
        "tags": ["crypto", "encryption", "owasp", "data-protection"],
    },
    {
        "id": "owasp_a03",
        "category": "OWASP Top 10",
        "title": "A03:2021 — Injection",
        "content": (
            "Injection يشمل SQL Injection, NoSQL Injection, OS Command Injection, "
            "LDAP Injection. يحدث عندما يتم تمرير بيانات غير موثوقة كمفسّر (interpreter). "
            "الوقاية: استخدام Prepared Statements / Parameterized Queries، "
            "التحقق من المدخلات (input validation)، استخدام ORMs، "
            "تجنب concatenate السلاسل في الاستعلامات."
        ),
        "tags": ["injection", "sql-injection", "command-injection", "owasp"],
    },
    {
        "id": "owasp_a04",
        "category": "OWASP Top 10",
        "title": "A04:2021 — Insecure Design",
        "content": (
            "Insecure Design يركز على العيوب في التصميم المعماري بدلاً من التنفيذ. "
            "يشمل: غياب نمذجة التهديدات (threat modeling)، عدم وجود حدود معدل (rate limiting)، "
            "تصميم لا يأخذ في الاعتبار حالات الفشل. "
            "الوقاية: نمذجة التهديدات، مبادئ التصميم الآمن، أنماط تصميم قابلة للاختبار."
        ),
        "tags": ["design", "architecture", "threat-modeling", "owasp"],
    },
    {
        "id": "owasp_a05",
        "category": "OWASP Top 10",
        "title": "A05:2021 — Security Misconfiguration",
        "content": (
            "Security Misconfiguration يشمل: تفعيل ميزات غير ضرورية، "
            "كلمات مرور افتراضية، رسائل خطأ تكشف معلومات حساسة، "
            "إعدادات أمان معطلة، رؤوس HTTP غير آمنة. "
            "الوقاية: إعدادات آمنة افتراضياً، حذف الميزات غير المستخدمة، "
            "إخفاء رسائل الخطأ التفصيلية في الإنتاج."
        ),
        "tags": ["misconfiguration", "hardening", "owasp"],
    },
    {
        "id": "owasp_a07",
        "category": "OWASP Top 10",
        "title": "A07:2021 — Identification and Authentication Failures",
        "content": (
            "Authentication Failures تشمل: السماح بالهجمات الآلية (brute force)، "
            "كلمات مرور ضعيفة، إدارة جلسات غير آمنة، عدم تطبيق MFA. "
            "الوقاية: سياسات كلمات مرور قوية، MFA، إدارة جلسات آمنة، "
            "rate limiting على محاولات تسجيل الدخول."
        ),
        "tags": ["authentication", "session-management", "owasp", "mfa"],
    },
    {
        "id": "owasp_a08",
        "category": "OWASP Top 10",
        "title": "A08:2021 — Software and Data Integrity Failures",
        "content": (
            "Integrity Failures تتعلق بالكود والمكونات غير الموثوقة. "
            "يشمل: تحميل الكود دون التحقق من التكامل، CI/CD غير آمن، "
            "تحديثات دون توقيع. "
            "الوقاية: التحقق من توقيع البرمجيات، قفل الإصدارات (lockfiles)، "
            "تأمين خطوط CI/CD، استخدام repos موثوقة."
        ),
        "tags": ["integrity", "supply-chain", "ci-cd", "owasp"],
    },
    {
        "id": "owasp_a09",
        "category": "OWASP Top 10",
        "title": "A09:2021 — Security Logging and Monitoring Failures",
        "content": (
            "Logging Failures تشمل: عدم تسجيل الأحداث الأمنية، "
            "عدم مراقبة السجلات، عدم التنبيه على الهجمات. "
            "الوقاية: تسجيل جميع أحداث المصادقة والتفويض والوصول، "
            "مراقبة في الوقت الفعلي، تنبيهات على السلوك المشبوه."
        ),
        "tags": ["logging", "monitoring", "siem", "owasp"],
    },
    {
        "id": "owasp_a10",
        "category": "OWASP Top 10",
        "title": "A10:2021 — Server-Side Request Forgery (SSRF)",
        "content": (
            "SSRF يحدث عندما يقوم الخادم بطلبات HTTP بناءً على مدخلات المستخدم "
            "دون تحقق كافٍ. يمكن استخدامه للوصول إلى خدمات داخلية، "
            "أجهزة وهمية (cloud metadata)، أو تنفيذ هجمات من الداخل. "
            "الوقاية: قائمة بيضاء للنطاقات المسموح بها، تعطيل الوصول "
            "إلى خدمات البيانات الوصفية (169.254.169.254)، فحص الاستجابات."
        ),
        "tags": ["ssrf", "owasp", "web"],
    },

    # --- CWE Common Weaknesses ---
    {
        "id": "cwe_79",
        "category": "CWE",
        "title": "CWE-79: Cross-site Scripting (XSS)",
        "content": (
            "XSS يحدث عندما يتم إدراج بيانات غير موثوقة في صفحة ويب دون تحقق أو تخطي مناسب. "
            "أنواع: Stored XSS (مخزن)، Reflected XSS (منعكس)، DOM-based XSS. "
            "الوقاية: HTML encoding/escaping، CSP (Content Security Policy)، "
            "استخدام أطر عمل تقوم بالتخريب تلقائياً (React, Angular)."
        ),
        "tags": ["xss", "cwe-79", "web", "frontend"],
    },
    {
        "id": "cwe_89",
        "category": "CWE",
        "title": "CWE-89: SQL Injection",
        "content": (
            "SQL Injection يحدث عند إدراج بيانات غير موثوقة في استعلام SQL. "
            "الاستغلال: تجاوز المصادقة، استخراج البيانات، تنفيذ أوامر إدارية، "
            "في بعض الحالات RCE. "
            "الوقاية: Parameterized queries / prepared statements، "
            "ORM، إجراءات مخزنة، فحص المدخلات (allowlist)."
        ),
        "tags": ["sql-injection", "cwe-89", "database", "web"],
    },
    {
        "id": "cwe_78",
        "category": "CWE",
        "title": "CWE-78: OS Command Injection",
        "content": (
            "OS Command Injection يحدث عند تمرير بيانات غير موثوقة إلى نظام التشغيل "
            "كأوامر. الاستغلال: تنفيذ أوامر عشوائية على الخادم. "
            "الوقاية: تجنب استدعاءات النظام، استخدام مكتبات بدلاً من أوامر shell، "
            "parameterized arguments، فحص صارم للمدخلات."
        ),
        "tags": ["command-injection", "cwe-78", "rce"],
    },
    {
        "id": "cwe_22",
        "category": "CWE",
        "title": "CWE-22: Path Traversal",
        "content": (
            "Path Traversal يسمح للمهاجم بالوصول إلى ملفات خارج المجلد المحدد. "
            "يستخدم تسلسلات مثل ../ للتنقل في نظام الملفات. "
            "الوقاية: تطبيع المسارات (canonicalization)، قائمة بيضاء للملفات، "
            "تجنب تمرير مدخلات المستخدم لمسارات الملفات."
        ),
        "tags": ["path-traversal", "cwe-22", "file-system"],
    },
    {
        "id": "cwe_502",
        "category": "CWE",
        "title": "CWE-502: Deserialization of Untrusted Data",
        "content": (
            "Deserialization غير الآمن يمكن أن يؤدي إلى RCE. "
            "يحدث عند فك تسلسل بيانات غير موثوقة من مصدر خارجي. "
            "الوقاية: تجنب تسلسل البيانات الحساسة، استخدام تنسيقات بيانات آمنة (JSON)، "
            "توقيع البيانات المتسلسلة، تجنب pickle في Python."
        ),
        "tags": ["deserialization", "cwe-502", "rce", "python"],
    },
    {
        "id": "cwe_798",
        "category": "CWE",
        "title": "CWE-798: Use of Hard-coded Credentials",
        "content": (
            "تخزين كلمات المرور أو المفاتيح في الكود المصدري مباشرة. "
            "مشكلة شائعة في الكود. "
            "الوقاية: استخدام متغيرات البيئة، أنظمة إدارة الأسرار "
            "(Vault, AWS Secrets Manager)، عدم commit المفاتيح."
        ),
        "tags": ["hardcoded-secrets", "cwe-798", "credentials"],
    },
    {
        "id": "cwe_327",
        "category": "CWE",
        "title": "CWE-327: Use of Broken or Risky Cryptographic Algorithm",
        "content": (
            "استخدام خوارزميات تشفير ضعيفة أو قديمة: MD5, SHA1, DES, RC4. "
            "الوقاية: استخدام خوارزميات حديثة: AES-256, SHA-256/512, "
            "ChaCha20، تجنب الخوارزميات المهجورة."
        ),
        "tags": ["weak-crypto", "cwe-327", "encryption"],
    },
    {
        "id": "cwe_918",
        "category": "CWE",
        "title": "CWE-918: Server-Side Request Forgery (SSRF)",
        "content": (
            "SSRF: يقوم الخادم بإجراء طلبات HTTP بناءً على مدخل المستخدم. "
            "يمكن استغلاله للوصول إلى خدمات داخلية أو بيانات وصفية سحابية. "
            "الوقاية: قائمة بيضاء للنطاقات المسموح بها، تعطيل redirect، "
            "حظر عناوين IP الداخلية (RFC 1918)."
        ),
        "tags": ["ssrf", "cwe-918", "web"],
    },

    # --- Mobile Security ---
    {
        "id": "mobile_owasp_m1",
        "category": "Mobile Security",
        "title": "M1: Improper Platform Usage",
        "content": (
            "استخدام غير صحيح لميزات النظام الأساسي في تطبيقات الهاتف. "
            "يشمل: إساءة استخدام Keychain/Keystore، تجاهل ضوابط النظام. "
            "الوقاية: اتباع إرشادات النظام الأساسي، استخدام Keychain/Keystore بشكل صحيح."
        ),
        "tags": ["mobile", "android", "ios", "owasp-mobile"],
    },
    {
        "id": "mobile_owasp_m2",
        "category": "Mobile Security",
        "title": "M2: Insecure Data Storage",
        "content": (
            "تخزين البيانات الحساسة بشكل غير آمن على الجهاز. "
            "يشمل: تخزين كلمات المرور في SharedPreferences/NSUserDefaults "
            "بدون تشفير، قواعد بيانات SQLite غير مشفرة. "
            "الوقاية: استخدام Keychain/Keystore، تشفير قواعد البيانات "
            "(SQLCipher)، تجاهل النسخ الاحتياطي للبيانات الحساسة."
        ),
        "tags": ["mobile", "data-storage", "encryption", "owasp-mobile"],
    },
    {
        "id": "mobile_owasp_m3",
        "category": "Mobile Security",
        "title": "M3: Insecure Communication",
        "content": (
            "نقل البيانات الحساسة دون تشفير أو باستخدام شهادات غير موثوقة. "
            "الوقاية: استخدام HTTPS/TLS، Certificate Pinning، "
            "تجاهل شهادات SSL غير الصالحة."
        ),
        "tags": ["mobile", "communication", "tls", "owasp-mobile"],
    },
    {
        "id": "android_permissions",
        "category": "Mobile Security",
        "title": "Android Dangerous Permissions",
        "content": (
            "أذونات Android الخطرة تتطلب موافقة المستخدم وتشمل: "
            "READ_CONTACTS, READ_SMS, ACCESS_FINE_LOCATION, RECORD_AUDIO, "
            "CAMERA, READ_EXTERNAL_STORAGE, SEND_SMS, CALL_PHONE. "
            "يجب تقليل هذه الأذونات قدر الإمكان وطلبها فقط عند الحاجة الفعلية."
        ),
        "tags": ["android", "permissions", "mobile"],
    },
    {
        "id": "ios_security",
        "category": "Mobile Security",
        "title": "iOS Security Best Practices",
        "content": (
            "أفضل ممارسات أمان iOS: استخدام Keychain لتخزين البيانات الحساسة، "
            "تمكين App Transport Security (ATS)، استخدام Data Protection API، "
            "تعطيل تصحيح الأخطاء في الإنتاج، تحقق من تكامل الكود، "
            "استخدام Sanitizer في البناء النهائي."
        ),
        "tags": ["ios", "mobile", "security", "best-practices"],
    },

    # --- Binary/RE Security ---
    {
        "id": "binary_protections",
        "category": "Binary Security",
        "title": "Binary Protection Mechanisms",
        "content": (
            "ميكانيزمات حماية الثنائيات: "
            "NX (Non-Executable Stack) — يمنع تنفيذ الكود في المكدس. "
            "PIE (Position Independent Executable) — ASLR على مستوى البرنامج. "
            "RELRO (Relocation Read-Only) — حماية GOT/PLT. "
            "Stack Canary — كشف تجاوز المكدس. "
            "FORTIFY_SOURCE — فحص حدود الدوال الخطرة. "
            "كل هذه الميكانيزمات يجب أن تكون مفعّلة في الإنتاج."
        ),
        "tags": ["binary", "elf", "protections", "nx", "pie", "relro"],
    },
    {
        "id": "mitre_attack",
        "category": "MITRE ATT&CK",
        "title": "MITRE ATT&CK Framework",
        "content": (
            "MITRE ATT&CK هو إطار معرفي للتكتيكات والتقنيات المستخدمة في الهجمات. "
            "يتضمن 14 تكتيك رئيسي: Initial Access, Execution, Persistence, "
            "Privilege Escalation, Defense Evasion, Credential Access, "
            "Discovery, Lateral Movement, Collection, Command and Control, "
            "Exfiltration, Impact. كل تكتيك يحتوي على تقنيات محددة."
        ),
        "tags": ["mitre", "attack", "threat-modeling", "framework"],
    },

    # --- Network Security ---
    {
        "id": "network_recon",
        "category": "Network Security",
        "title": "Network Reconnaissance Tools",
        "content": (
            "أدوات استكشاف الشبكات: "
            "Nmap — مسح المنافذ واكتشاف الخدمات. "
            "Gobuster — اكتشاف المجلدات والنطاقات الفرعية المخفية. "
            "Nikto — فحص ثغرات خوادم الويب. "
            "SQLMap — فحص وإ exploiting حقن SQL. "
            "Nuclei — فحص الثغرات المعروفة باستخدام قوالب. "
            "يجب استخدام هذه الأدوات فقط على أنظمة لديك إذن لفحصها."
        ),
        "tags": ["network", "recon", "nmap", "scanning"],
    },
    {
        "id": "web_security_headers",
        "category": "Web Security",
        "title": "Security HTTP Headers",
        "content": (
            "رؤوس HTTP الأمنية المهمة: "
            "Strict-Transport-Security (HSTS) — فرض HTTPS. "
            "Content-Security-Policy (CSP) — منع XSS. "
            "X-Frame-Options — منع clickjacking. "
            "X-Content-Type-Options: nosniff — منع MIME sniffing. "
            "Referrer-Policy — التحكم في معلومات الـ Referrer. "
            "Permissions-Policy — التحكم في ميزات المتصفح."
        ),
        "tags": ["web", "headers", "csp", "hsts"],
    },
    {
        "id": "api_security",
        "category": "API Security",
        "title": "OWASP API Security Top 10",
        "content": (
            "OWASP API Security Top 10: "
            "1. Broken Object Level Authorization (BOLA). "
            "2. Broken Authentication. "
            "3. Excessive Data Exposure. "
            "4. Lack of Rate Limiting. "
            "5. Broken Function Level Authorization. "
            "6. Mass Assignment. "
            "7. Security Misconfiguration. "
            "8. Injection. "
            "9. Improper Assets Management. "
            "10. Insufficient Logging & Monitoring."
        ),
        "tags": ["api", "owasp-api", "authorization", "bola"],
    },

    # --- Supply Chain Security ---
    {
        "id": "supply_chain",
        "category": "Supply Chain Security",
        "title": "Software Supply Chain Security",
        "content": (
            "أمن سلسلة التوريد البرمجية: "
            "فحص التبعيات (pip-audit, safety, npm audit). "
            "فحص ملفات ML (modelscan, picklescan) — ملفات pickle قد تحتوي على كود خبيث. "
            "SBOM (Software Bill of Materials) — توثيق جميع المكونات. "
            "SLSA Framework — مستويات ضمان سلامة سلسلة التوريد. "
            "توقيع الحزم (Sigstore, GPG)."
        ),
        "tags": ["supply-chain", "dependencies", "sbom", "slsa"],
    },
]


class SecurityKnowledgeModule:
    """
    وحدة المعرفة الأمنية
    -------------------
    تدير قاعدة معرفة متخصصة في الأمن السيبراني.

    تستخدم ChromaDB للتخزين والاسترجاع الدلالي،
    مع fallback إلى بحث نصي بسيط.
    """

    def __init__(self, persist_dir: str = "./data/chroma_security",
                 collection_name: str = "security_knowledge"):
        self.persist_dir = persist_dir
        self.collection_name = collection_name
        self._chroma = None
        self._embeddings = None
        self._retriever = None
        self._initialized = False
        self._documents = SECURITY_KNOWLEDGE_BASE

    def initialize(self) -> bool:
        """تهيئة قاعدة المعرفة الأمنية."""
        if self._initialized:
            return True

        try:
            from langchain_community.vectorstores import Chroma
            from langchain_openai import OpenAIEmbeddings
            import os

            if not os.getenv("OPENAI_API_KEY"):
                logger.info("لا يوجد OPENAI_API_KEY — استخدام البحث النصي")
                self._initialized = True
                return True

            self._embeddings = OpenAIEmbeddings()
            os.makedirs(self.persist_dir, exist_ok=True)

            self._chroma = Chroma.from_documents(
                documents=[
                    {
                        "page_content": doc["content"],
                        "metadata": {
                            "id": doc["id"],
                            "category": doc["category"],
                            "title": doc["title"],
                            "tags": ",".join(doc.get("tags", [])),
                        }
                    }
                    for doc in self._documents
                ],
                embedding=self._embeddings,
                persist_directory=self.persist_dir,
                collection_name=self.collection_name,
            )
            self._retriever = self._chroma.as_retriever(search_kwargs={"k": 5})
            logger.info(f"تم تهيئة قاعدة المعرفة الأمنية بـ {len(self._documents)} وثيقة")
            self._initialized = True
            return True

        except Exception as e:
            logger.warning(f"تعذر تهيئة ChromaDB — استخدام البحث النصي: {e}")
            self._initialized = True
            return True

    def query(self, question: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """
        البحث في قاعدة المعرفة الأمنية.

        Args:
            question: سؤال أو استعلام
            top_k: عدد النتائج

        Returns:
            قائمة بالنتائج المتوافقة
        """
        self.initialize()

        # محاولة البحث الدلالي عبر ChromaDB
        if self._retriever is not None:
            try:
                docs = self._retriever.invoke(question)[:top_k]
                return [
                    {
                        "content": doc.page_content,
                        "metadata": doc.metadata,
                        "source": "chromadb",
                    }
                    for doc in docs
                ]
            except Exception as e:
                logger.warning(f"خطأ في البحث الدلالي — fallback: {e}")

        # Fallback: بحث نصي بسيط
        return self._text_search(question, top_k)

    def _text_search(self, query: str, top_k: int) -> List[Dict[str, Any]]:
        """بحث نصي بسيط (fallback)."""
        query_lower = query.lower()
        query_words = set(query_lower.split())
        scored = []

        for doc in self._documents:
            # حساب النقاط بناءً على تطابق الكلمات
            content_lower = doc["content"].lower()
            title_lower = doc["title"].lower()
            tags_lower = " ".join(doc.get("tags", [])).lower()

            score = 0
            for word in query_words:
                if word in content_lower:
                    score += 2
                if word in title_lower:
                    score += 3
                if word in tags_lower:
                    score += 4

            if score > 0:
                scored.append((score, doc))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [
            {
                "content": doc["content"],
                "metadata": {
                    "id": doc["id"],
                    "category": doc["category"],
                    "title": doc["title"],
                    "tags": doc.get("tags", []),
                },
                "source": "text-search",
                "score": score,
            }
            for score, doc in scored[:top_k]
        ]

    def get_by_category(self, category: str) -> List[Dict[str, Any]]:
        """الحصول على جميع الوثائق في فئة محددة."""
        return [
            doc for doc in self._documents
            if doc["category"].lower() == category.lower()
        ]

    def get_all_categories(self) -> List[str]:
        """الحصول على قائمة بجميع الفئات."""
        return list(set(doc["category"] for doc in self._documents))

    def get_by_id(self, doc_id: str) -> Optional[Dict[str, Any]]:
        """الحصول على وثيقة بواسطة المعرف."""
        for doc in self._documents:
            if doc["id"] == doc_id:
                return doc
        return None

    def add_document(self, doc: Dict[str, Any]) -> bool:
        """إضافة وثيقة جديدة إلى قاعدة المعرفة."""
        required = ["id", "category", "title", "content"]
        if not all(k in doc for k in required):
            return False
        self._documents.append(doc)
        return True

    def get_statistics(self) -> Dict[str, int]:
        """الحصول على إحصائيات قاعدة المعرفة."""
        categories = {}
        for doc in self._documents:
            cat = doc["category"]
            categories[cat] = categories.get(cat, 0) + 1
        return {
            "total_documents": len(self._documents),
            "categories": categories,
        }
