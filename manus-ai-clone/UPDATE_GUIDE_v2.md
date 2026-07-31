# دليل تحديث Manus AI Clone v2.0
## الأدوات والوحدات الجديدة المضافة بناءً على وثيقة البحث

---

## ملخص التحديثات

تم تطوير المشروع بناءً على ملف البحث الشامل عن الأدوات والوكلاء مفتوحة المصدر. تمت إضافة **31 أداة جديدة** و **4 وحدات جديدة** و **10 فئات إعداد جديدة**، مع إصلاح أخطاء موجودة في الملفات الأصلية.

### الإحصائيات النهائية

| المؤشر | قبل التحديث | بعد التحديث |
|--------|-------------|-------------|
| الأدوات (غير الأمنية) | 60 | 91 |
| الأدوات الأمنية | 72 | 72 |
| إجمالي الأدوات | 132 | 163 |
| الوحدات (Modules) | 11 | 15 |
| فئات الإعداد (Config) | 7 | 17 |
| ملفات Python | 37 | 45 |

---

## الأدوات الجديدة (8 ملفات، 31 أداة)

### 1. أدوات YouTube (`tools/youtube_tools.py`)
**المصدر المفتوح:** youtube-transcript-api (MIT License)

| الأداة | الوصف |
|--------|-------|
| `get_youtube_transcript` | استخراج النص الكامل لأي فيديو YouTube مع دعم الطوابع الزمنية واللغات المتعددة |
| `summarize_youtube_video` | تلخيص الفيديو تلقائياً باستخدام LM Studio |
| `list_youtube_transcript_languages` | عرض اللغات المتاحة للنصوص في الفيديو |

**التبعيات:** `youtube-transcript-api>=0.6.2`

### 2. أدوات الرؤية الحاسوبية (`tools/vision_tools.py`)
**النماذج المدعومة:** Qwen2.5-VL, LLaVA (عبر LM Studio)

| الأداة | الوصف |
|--------|-------|
| `analyze_image` | تحليل الصورة والإجابة عن أسئلة حول محتواها |
| `extract_text_from_image_vision` | استخراج النص من الصور باستخدام نماذج الرؤية (OCR ذكي) |
| `describe_image_scene` | وصف مفصل لمحتوى الصورة |
| `compare_images` | مقارنة صورتين وتحديد أوجه التشابه والاختلاف |

**التبعيات:** `Pillow>=10.0.0`, LM Studio بنموذج رؤية

### 3. أدوات تحويل النص إلى صوت (`tools/tts_tools.py`)
**المحركات المدعومة:** Kokoro (عالي الجودة), Piper (خفيف), gTTS (سحابي)

| الأداة | الوصف |
|--------|-------|
| `generate_speech` | تحويل النص إلى صوت مع اختيار تلقائي للمحرك الأفضل المتاح |
| `list_available_tts_voices` | عرض الأصوات المتاحة للمحركات المثبتة |

**التبعيات:** `gTTS>=2.5.0`, `soundfile>=0.12.0`، واختيارياً `kokoro-onnx` أو `piper-tts`

### 4. أدوات Notion (`tools/notion_tools.py`)
**المصدر المفتوح:** notion-client (MIT License)

| الأداة | الوصف |
|--------|-------|
| `notion_search` | البحث في صفحات وقواعد بيانات Notion |
| `notion_create_page` | إنشاء صفحة جديدة في قاعدة بيانات Notion |
| `notion_read_page` | قراءة محتوى صفحة Notion |
| `notion_append_content` | إضافة محتوى إلى صفحة موجودة |
| `notion_list_databases` | عرض جميع قواعد البيانات المتاحة |

**التبعيات:** `notion-client>=2.2.0`، يتطلب `NOTION_TOKEN`

### 5. أدوات Google Calendar (`tools/calendar_tools.py`)
**المصدر المفتوح:** google-api-python-client (Apache 2.0)

| الأداة | الوصف |
|--------|-------|
| `list_calendar_events` | عرض الأحداث القادمة في التقويم |
| `create_calendar_event` | إنشاء حدث جديد مع دعم الحضور والموقع |
| `search_calendar_events` | البحث في الأحداث بكلمة مفتاحية |
| `delete_calendar_event` | حذف حدث من التقويم |
| `list_calendar_list` | عرض جميع التقاويم المتاحة |

**التبعيات:** `google-api-python-client>=2.140.0`, `google-auth-oauthlib>=1.2.0`، يتطلب ملف OAuth 2.0

### 6. أدوات Excel/CSV (`tools/excel_tools.py`)
**المصدر المفتوح:** pandas, openpyxl (BSD License)

| الأداة | الوصف |
|--------|-------|
| `read_excel_file` | قراءة ملفات Excel مع تحديد الورقة وعدد الصفوف |
| `list_excel_sheets` | عرض جميع الأوراق في ملف Excel |
| `convert_excel_to_csv` | تحويل Excel إلى CSV |
| `convert_excel_to_json` | تحويل Excel إلى JSON مع تحديد التوجيه |
| `read_csv_file` | قراءة ملفات CSV مع دعم الترميزات المختلفة |
| `convert_csv_to_json` | تحويل CSV إلى JSON |
| `convert_json_to_csv` | تحويل JSON إلى CSV |

**التبعيات:** `pandas>=2.2.0`, `openpyxl>=3.1.0`, `xlrd>=2.0.1`

### 7. أدوات الإحصاء المتقدم (`tools/statistics_tools.py`)
**المصدر المفتوح:** scipy, numpy (BSD License)

| الأداة | الوصف |
|--------|-------|
| `calculate_statistics` | حساب الإحصائيات الوصفية (الوسط، الانحراف، الوسيط...) |
| `detect_outliers` | كشف القيم الشاذة بطريقتي Z-score و IQR |
| `clean_data` | تنظيف البيانات (إزالة التكرارات، ملء القيم المفقودة) |
| `correlation_analysis` | تحليل الارتباط بين المتغيرات (Pearson, Spearman, Kendall) |
| `hypothesis_test` | اختبار الفرضيات الإحصائية (t-test, chi-square, ANOVA) |

**التبعيات:** `scipy>=1.13.0`, `numpy>=1.26.0`

### 8. أدوات تقييم RAG (`tools/rag_evaluator.py`)
**المصدر المفتوح:** Ragas (Apache 2.0)

| الأداة | الوصف |
|--------|-------|
| `evaluate_rag_quality` | تقييم جودة نظام RAG بمقاييس متعددة |
| `evaluate_single_rag_response` | تقييم إجابة واحدة من RAG |
| `generate_rag_test_dataset` | توليد مجموعة اختبار تلقائياً من المستندات |

**المقاييس المدعومة:** faithfulness, answer_relevancy, context_precision, context_recall

**التبعيات:** `ragas>=0.1.0`, `datasets>=2.20.0`

---

## الوحدات الجديدة (4 ملفات)

### 1. وحدة التضمين المحسّنة (`modules/embeddings.py`)
تغليف وإعادة تصدير `EmbeddingManager` مع دعم نماذج متعددة:
- **BAAI/bge-m3** — الأفضل للغة العربية (1024 بُعد)
- **paraphrase-multilingual-MiniLM-L12-v2** — الافتراضي (384 بُعد)
- **all-MiniLM-L6-v2** — الأخف والأسرع (384 بُعد)

**الدوال المصدرة:** `EmbeddingManager`, `get_embedding_manager()`, `list_supported_embedding_models()`, `upgrade_to_bge_m3()`

### 2. وحدة البحث العميق (`modules/deep_research.py`)
تكامل مع GPT Researcher للبحوث الشاملة متعددة المصادر:
- تقوم بجمع المعلومات من مصادر متعددة تلقائياً
- تنتج تقارير منظمة مع الاستشهادات
- آلية احتياطية باستخدام DuckDuckGo + LLM في حال عدم تثبيت gpt-researcher

**الصنف المصدّر:** `DeepResearchModule` مع دوال `research()`, `get_detailed_subqueries()`

### 3. وحدة ذاكرة الوكيل (`modules/agent_memory.py`)
ذاكرة طويلة الأمد للوكلاء باستخدام Mem0 مع آلية احتياطية محلية:
- **`add_memory()`** — إضافة ذكرى جديدة
- **`search_memories()`** — بحث دلالي في الذكريات
- **`get_all_memories()`** — استرجاع جميع الذكريات
- **`delete_memory()`** — حذف ذكرى محددة
- **`get_memory_summary()`** — ملخص الذكريات

**الصنف المصدّر:** `AgentMemory` مع `get_agent_memory()` (Singleton)

### 4. وحدة التخزين المؤقت Redis (`modules/redis_cache.py`)
تخزين مؤقت ذكي مع دعم decorator للدوال:
- **`get()` / `set()` / `delete()`** — عمليات أساسية
- **`cached()`** — decorator لتخزين نتائج الدوال تلقائياً
- **`cached_llm_call()`** — تخزين استدعاءات LLM مؤقتاً
- **`get_stats()`** — إحصائيات (hits, misses, sets, errors)
- يعمل بوضع عدم التفعيل (no-op) عند عدم توفر Redis

**الصنف المصدّر:** `RedisCache` مع `get_redis_cache()` (Singleton)

---

## فئات الإعداد الجديدة (10 فئات في `config/settings.py`)

| الفئة | الوصف | متغيرات البيئة الرئيسية |
|-------|-------|--------------------------|
| `YouTubeConfig` | إعدادات YouTube | `YOUTUBE_DEFAULT_LANGUAGE`, `YOUTUBE_MAX_SUMMARY_LENGTH` |
| `VisionConfig` | إعدادات الرؤية الحاسوبية | `VISION_MODEL`, `VISION_DEFAULT_DETAIL` |
| `TTSConfig` | إعدادات تحويل النص لصوت | `TTS_DEFAULT_ENGINE`, `KOKORO_MODEL_PATH`, `PIPER_PATH` |
| `NotionConfig` | إعدادات Notion | `NOTION_TOKEN`, `NOTION_API_VERSION` |
| `CalendarConfig` | إعدادات Google Calendar | `GOOGLE_CREDENTIALS_FILE`, `CALENDAR_TIMEZONE` |
| `EmbeddingConfig` | إعدادات نماذج التضمين | `EMBEDDING_MODEL`, `BGE_M3_MODEL`, `RERANKER_MODEL` |
| `RAGEvalConfig` | إعدادات تقييم RAG | `RAG_EVAL_METRICS`, `RAG_EVAL_NUM_QUESTIONS` |
| `DeepResearchConfig` | إعدادات البحث العميق | `DEEP_RESEARCH_ENABLED`, `DEEP_RESEARCH_REPORT_TYPE` |
| `AgentMemoryConfig` | إعدادات ذاكرة الوكيل | `AGENT_MEMORY_ENABLED`, `AGENT_MEMORY_PROVIDER` |
| `RedisCacheConfig` | إعدادات Redis Cache | `REDIS_CACHE_ENABLED`, `REDIS_CACHE_TTL` |

---

## إصلاحات الأخطاء في الملفات الأصلية

أثناء عملية التطوير والتحقق، تم اكتشاف وإصلاح أخطاء في الملفات الأصلية:

1. **`tools/browser_tools.py`** (سطر 183): استخدام `string` كنوع بدلاً من `str` — تم الإصلاح
2. **`tools/mobile_security_tools.py`**: استخدام `re` بدون استيراده — تمت إضافة `import re`
3. **`tools/deploy_tools.py`**: استخدام `os` بدون استيراده — تمت إضافة `import os`
4. **`tools/data_tools.py`**: استخدام `json` بدون استيراده — تمت إضافة `import json`
5. **`tools/__init__.py`**: محاولة دمج `dict` مع `+` في `SECURITY_ALL_TOOLS` — تم تحويلها إلى `list()` أولاً

---

## ملف Docker الجديد

تم إنشاء `Dockerfile` في الجذر لحل مشكلة `docker-compose.yml` الذي يستخدم `build: .`:
- مبني على `python:3.11-slim`
- يثبت جميع التبعيات النظامية + Playwright
- يشغل خادم API (uvicorn) وواجهة Streamlit معاً
- يكشف المنفذين 8000 و 8501
- يتضمن HEALTHCHECK

---

## التبعيات الجديدة في `requirements.txt`

تمت إضافة الحزم التالية:

```
# YouTube
youtube-transcript-api>=0.6.2

# الرؤية
Pillow>=10.0.0

# TTS
gTTS>=2.5.0
soundfile>=0.12.0

# Notion
notion-client>=2.2.0

# Google Calendar
google-api-python-client>=2.140.0
google-auth-oauthlib>=1.2.0
google-auth-httplib2>=0.2.0

# Excel
xlrd>=2.0.1
tables>=3.9.0

# الإحصاء
scipy>=1.13.0
numpy>=1.26.0

# تقييم RAG
ragas>=0.1.0
datasets>=2.20.0

# البحث العميق
gpt-researcher>=0.5.0
```

---

## كيفية الاستخدام

### 1. تثبيت التبعيات الجديدة

```bash
pip install -r requirements.txt
```

### 2. إعداد متغيرات البيئة

انسخ `.env.example` إلى `.env` واملأ القيم المطلوبة:

```bash
cp .env.example .env
```

### 3. الإعدادات الاختيارية حسب الأداة

- **YouTube:** لا يحتاج أي إعداد — يعمل مباشرة
- **Vision:** شغّل نموذج رؤية في LM Studio (مثل Qwen2.5-VL)
- **TTS:** gTTS يعمل مباشرة؛ لتثبيت Kokoro: `pip install kokoro-onnx`
- **Notion:** أنشئ تكامل في notion.so واحصل على الرمز، ضعه في `NOTION_TOKEN`
- **Calendar:** أنشئ مشروع في Google Cloud Console، فعّل Calendar API، نزّل `credentials.json`
- **Embeddings:** النموذج الافتراضي يعمل مباشرة؛ للترقية إلى bge-m3: `EMBEDDING_MODEL=BAAI/bge-m3`
- **RAG Evaluation:** يحتاج LM Studio لتشغيله
- **Deep Research:** فعّل بـ `DEEP_RESEARCH_ENABLED=true` وثبّت `gpt-researcher`
- **Agent Memory:** يعمل محلياً افتراضياً؛ لاستخدام Mem0: `AGENT_MEMORY_PROVIDER=mem0`
- **Redis Cache:** فعّل بـ `REDIS_CACHE_ENABLED=true` بعد تشغيل Redis

### 4. التشغيل

```bash
# عبر Docker
docker-compose up --build

# أو يدوياً
uvicorn api.main:app --host 0.0.0.0 --port 8000
streamlit run ui/streamlit_app.py
```

---

## بنية الملفات الجديدة

```
manus-ai-clone/
├── tools/
│   ├── youtube_tools.py        ← جديد (3 أدوات)
│   ├── vision_tools.py         ← جديد (4 أدوات)
│   ├── tts_tools.py            ← جديد (2 أدوات)
│   ├── notion_tools.py         ← جديد (5 أدوات)
│   ├── calendar_tools.py       ← جديد (5 أدوات)
│   ├── excel_tools.py          ← جديد (7 أدوات)
│   ├── statistics_tools.py     ← جديد (5 أدوات)
│   ├── rag_evaluator.py        ← جديد (3 أدوات)
│   └── __init__.py             ← محدّث (تسجيل جميع الأدوات)
├── modules/
│   ├── embeddings.py           ← جديد (وحدة التضمين)
│   ├── deep_research.py        ← جديد (البحث العميق)
│   ├── agent_memory.py         ← جديد (ذاكرة الوكيل)
│   ├── redis_cache.py          ← جديد (التخزين المؤقت)
│   └── __init__.py             ← محدّث (تصدير جميع الوحدات)
├── config/
│   └── settings.py             ← محدّث (10 فئات إعداد جديدة)
├── Dockerfile                  ← جديد (Docker شامل)
├── requirements.txt            ← محدّث (تبعيات جديدة)
├── .env.example                ← محدّث (متغيرات بيئة جديدة)
└── UPDATE_GUIDE_v2.md          ← هذا الدليل
```

---

## أولويات التطبيق المستقبلية

بناءً على وثيقة البحث، يمكن إضافة المزيد من الأدوات في مراحل لاحقة:

### الأولوية الفضية (Silver Priority)
- **E2B Code Interpreter** — بيئة تنفيذ كود سحابية آمنة
- **Argos Translate** — ترجمة محلية بدون إنترنت
- **Open Interpreter** — وكيل تنفيذ كود محلي
- **Browser Use** — تحكم متقدم في المتصفح بالذكاء الاصطناعي

### الأولوية البرونزية (Bronze Priority)
- **AutoGen** — نظام وكلاء متعددي من Microsoft
- **CrewAI** — إطار عمل للوكلاء المتعاونين (مضاف في requirements)
- **MetaGPT** — وكلاء برمجيين متخصصين
- **ChatDev** — تطوير برمجيات بالمحادثة

---

*تم إنشاء هذا الدليل كجزء من تطوير Manus AI Clone v2.0 بناءً على وثيقة البحث الشاملة عن الأدوات والوكلاء مفتوحة المصدر.*
