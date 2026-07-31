# 🤖 Manus AI Clone v2.0 — وكيل ذكي مستقل

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://python.org)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![LangGraph](https://img.shields.io/badge/Powered%20by-LangGraph-purple.svg)](https://langchain.com/langgraph)

نسخة محسّنة من [Manus AI Clone](https://github.com/Apo-sagr/New-Project-Name) — وكيل ذكي مستقل مبني على **LangGraph** و**LangChain** مع قدرات متعددة الوكلاء (Multi-Agent).

## ✨ الميزات الجديدة (v2.0)

| الميزة | الوصف |
|--------|-------|
| 🔍 **بحث عميق** | بحث شامل عبر مصادر متعددة (DuckDuckGo, Brave, SearXNG) مع استخراج محتوى الصفحات |
| 💻 **وكيل برمجة** | كتابة، تنفيذ، إصلاح، ومراجعة الكود تلقائياً |
| 📊 **تحليل بيانات** | قراءة CSV/Excel/SQL، تحليل إحصائي، رسوم بيانية تفاعلية |
| 🧠 **ذاكرة ذكية** | Mem0 + SQLite للذاكرة طويلة الأمد مع استرجاع دلالي |
| 📧 **بريد + Telegram + Slack** | أدوات إنتاجية كاملة |
| 🎯 **RAG محسّن** | Hybrid Search + Reranking + Multi-Query |
| 📈 **مراقبة** | Langfuse Integration + Metrics Tracking |
| 🖥️ **واجهة Chainlit** | واجهة تفاعلية احترافية |
| ⚡ **أداء** | Parallel Execution + Smart Model Selection + Cache |
| 🔐 **أمن سيبراني** | Pentest + SAST + Reversing + Mobile Security |

## 🏗️ المعمارية

```
┌─────────────────────────────────────────────────────┐
│                  واجهات الاستخدام                    │
│  Streamlit │ Chainlit │ API (FastAPI) │ Telegram Bot  │
└──────────────────────┬──────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────────┐
│              MultiAgentCoordinator                    │
│         (LangGraph Orchestrator)                      │
│  Planner → Executor → Verifier → Loop                 │
└──────────────────────┬──────────────────────────────┘
                       │
     ┌─────────────────┼─────────────────┐
     │                 │                 │
┌────▼────┐     ┌─────▼─────┐     ┌─────▼────┐
│ وكلاء   │     │  وكلاء    │     │  وكلاء   │
│ أساسية  │     │  جديدة   │     │  أمنية  │
│ Planner │     │ Deep      │     │ Pentest  │
│ Executor│     │ Research  │     │ SAST     │
│ Verifier│     │ Code      │     │ Reverse  │
└────┬────┘     │ Data      │     │ Mobile   │
     │          │ Analysis  │     └──────────┘
     │          │ Memory    │
     │          └─────┬─────┘
     │                │
┌────▼────────────────▼─────────────────────────────┐
│                    الأدوات (Tools)                   │
│ Browser │ Search │ Shell │ File │ Email │ Telegram │
│ GitHub  │ SQL    │ OCR   │Whisper│ Plotly │ RAG     │
└────────────────────────────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────────┐
│               البنية التحتية                          │
│  PostgreSQL │ Redis │ ChromaDB │ Qdrant │ SearXNG    │
│  Langfuse (مراقبة) │ Mem0 (ذاكرة دلالية)             │
└─────────────────────────────────────────────────────┘
```

## 🚀 التشغيل السريع

### 1. الاستنساخ والإعداد

```bash
git clone https://github.com/Apo-sagr/New-Project-Name.git
cd New-Project-Name
cp .env.example .env
# عدّل .env وأضف مفاتيح API
```

### 2. تثبيت التبعيات

```bash
pip install -r requirements.txt
playwright install chromium
```

### 3. تشغيل عبر Docker (موصى به)

```bash
docker compose up -d
```

### 4. تشغيل الواجهات

```bash
# واجهة Streamlit
streamlit run ui/app.py --server.port 8501

# واجهة Chainlit (جديد!)
chainlit run chainlit_app.py --port 8000

# واجهة API
uvicorn api.server:app --host 0.0.0.0 --port 8000
```

## 📁 هيكل المشروع

```
manus-ai-dev/
├── agents/                     # الوكلاء
│   ├── base_agent.py          # الفئة الأساسية
│   ├── planner_agent.py       # وكيل التخطيط
│   ├── execution_agent.py     # وكيل التنفيذ
│   ├── verification_agent.py  # وكيل التحقق
│   ├── coordinator.py         # المنسق (LangGraph)
│   ├── security_agents.py     # الوكلاء الأمنيون
│   ├── deep_research_agent.py # وكيل البحث العميق (جديد)
│   ├── code_agent.py          # وكيل البرمجة (جديد)
│   ├── data_analysis_agent.py # وكيل تحليل البيانات (جديد)
│   └── memory_agent.py        # وكيل الذاكرة (جديد)
├── tools/                      # الأدوات
│   ├── browser_tools.py
│   ├── search_tools.py
│   ├── shell_tools.py
│   ├── file_tools.py
│   ├── advanced_search_tools.py   # بحث متقدم (جديد)
│   ├── productivity_tools.py      # إنتاجية (جديد)
│   ├── data_tools.py              # بيانات (جديد)
│   └── advanced_rag_tools.py      # RAG محسّن (جديد)
├── modules/                    # الوحدات
│   ├── embeddings.py          # Embeddings
│   ├── advanced_rag.py        # RAG محسّن (جديد)
│   ├── architecture_enhancements.py  # تحسينات معمارية (جديد)
│   └── monitoring.py          # مراقبة (جديد)
├── config/
│   └── settings.py            # إعدادات التطبيق
├── data/                      # بيانات ومعرفة
├── ui/                        # واجهات المستخدم
│   ├── app.py                 # Streamlit
│   └── chainlit_app.py        # Chainlit (جديد)
├── chainlit_app.py            # واجهة Chainlit (جديد)
├── api/                       # واجهة API
├── docker-compose.yml         # Docker Compose (محدّث)
├── requirements.txt           # التبعيات (محدّث)
├── .env.example               # متغيرات البيئة (محدّث)
└── README.md                  # هذا الملف
```

## 🧠 الوكلاء المتاحون

| الوكيل | الدور | الحالة |
|--------|-------|--------|
| PlannerAgent | تخطيط المهام وتفكيكها | ✅ موجود |
| ExecutionAgent | تنفيذ المهام عبر الأدوات | ✅ موجود |
| VerificationAgent | التحقق من صحة النتائج | ✅ موجود |
| SecurityPentestAgent | اختبار الاختراق | ✅ موجود |
| SecurityAuditAgent | تدقيق الكود (SAST) | ✅ موجود |
| SecurityReversingAgent | الهندسة العكسية | ✅ موجود |
| MobileSecurityAgent | فحص تطبيقات الهاتف | ✅ موجود |
| **DeepResearchAgent** | **بحث عميق شامل** | **🆕 جديد** |
| **CodeAgent** | **برمجة ومراجعة كود** | **🆕 جديد** |
| **DataAnalysisAgent** | **تحليل بيانات ورسوم** | **🆕 جديد** |
| **MemoryAgent** | **ذاكرة وتعلم** | **🆕 جديد** |

## 🔧 الأدوات المتاحة

| الفئة | الأدوات | الحالة |
|-------|---------|--------|
| المتصفح | Chrome, Firefox | ✅ |
| البحث | DuckDuckGo, Tavily | ✅ |
| البحث المتقدم | SearXNG, Brave, Firecrawl | 🆕 |
| البرمجة | Python, JS, Bash | ✅ |
| الملفات | قراءة، كتابة، تنظيم | ✅ |
| البريد | Gmail, Outlook | 🆕 |
| Telegram | إرسال/استقبال | 🆕 |
| Slack | إرسال/استقبال | 🆕 |
| GitHub | PR, Issues, Code | 🆕 |
| SQL | PostgreSQL, MySQL, SQLite | 🆕 |
| OCR | PaddleOCR | 🆕 |
| Whisper | تحويل صوت لنص | 🆕 |
| Plotly | رسوم بيانية تفاعلية | 🆕 |
| ترجمة | ترجمة نصوص | 🆕 |
| RAG محسّن | Hybrid + Reranking | 🆕 |

## 📋 الترخيص

MIT License — مجاني للاستخدام الشخصي والتجاري.

---

> **ملاحظة:** هذا المشروع مبني على الكود المفتوح المصدر لمشروع [Manus AI Clone الأصلي](https://github.com/Apo-sagr/New-Project-Name) مع إضافات وتحسينات كبيرة.
