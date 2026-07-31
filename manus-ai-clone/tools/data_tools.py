# ============================================================
# tools/data_tools.py — أدوات البيانات والتحليل والوسائط
# ============================================================
"""
أدوات البيانات والتحليل:
- استعلام قواعد بيانات SQL
- إنشاء رسوم بيانية (Plotly)
- OCR (استخراج نص من صور)
- تحويل صوت لنص (Whisper)
- ترجمة (LibreTranslate)
"""

from langchain_core.tools import tool
from typing import Optional
import logging
import os
import json

logger = logging.getLogger(__name__)


# ---------------------------------------------------------- #
# قواعد بيانات SQL
# ---------------------------------------------------------- #

@tool
def sql_query(
    query: str,
    database_type: str = "sqlite",
    database_url: str = "",
    output_file: str = "",
) -> str:
    """
    تنفيذ استعلام SQL على قاعدة بيانات.

    Args:
        query: استعلام SQL (SELECT, INSERT, UPDATE, DELETE, CREATE)
        database_type: نوع قاعدة البيانات: "sqlite", "postgresql", "mysql"
        database_url: رابط قاعدة البيانات
            - SQLite: مسار الملف مثل "/path/to/db.sqlite"
            - PostgreSQL: "postgresql://user:pass@host:5432/dbname"
            - MySQL: "mysql://user:pass@host:3306/dbname"
        output_file: مسار ملف CSV لحفظ النتائج (اختياري)

    Returns:
        نتائج الاستعلام بتنسيق جدول
    """
    try:
        from sqlalchemy import create_engine, text
        import pandas as pd

        # الحصول على رابط قاعدة البيانات
        if not database_url:
            if database_type == "sqlite":
                database_url = os.getenv("SQLITE_DB_PATH", "sqlite:///data.db")
            elif database_type == "postgresql":
                database_url = os.getenv("DATABASE_URL", "postgresql://manus:manus@localhost:5432/manus_db")
            elif database_type == "mysql":
                database_url = os.getenv("MYSQL_URL", "mysql://root@localhost:3306/mydb")

        engine = create_engine(database_url, pool_pre_ping=True)

        # تنفيذ الاستعلام
        is_select = query.strip().upper().startswith(("SELECT", "WITH", "SHOW", "DESCRIBE", "PRAGMA"))

        if is_select:
            with engine.connect() as conn:
                result = conn.execute(text(query))
                columns = result.keys()
                rows = [dict(row._mapping) for row in result]

            if not rows:
                return f"✅ تم تنفيذ الاستعلام بنجاح — لا توجد نتائج.\nالاستعلام: {query}"

            # تنسيق كجدول
            import json
            result_str = f"✅ نتائج الاستعلام ({len(rows)} صف، {len(columns)} عمود):\n\n"

            # عرض أول 20 صف فقط
            display_rows = rows[:20]
            result_str += json.dumps(display_rows, ensure_ascii=False, indent=2, default=str)

            if len(rows) > 20:
                result_str += f"\n\n... [تم عرض أول 20 صف من أصل {len(rows)}]"

            # حفظ كـ CSV إذا طُلب
            if output_file:
                df = pd.DataFrame(rows)
                df.to_csv(output_file, index=False, encoding="utf-8-sig")
                result_str += f"\n\n📁 تم حفظ النتائج في: {output_file}"

            return result_str

        else:
            with engine.connect() as conn:
                conn.execute(text(query))
                conn.commit()

            return f"✅ تم تنفيذ الاستعلام بنجاح: {query}"

    except Exception as e:
        return f"❌ خطأ في SQL: {str(e)[:500]}"


@tool
def list_database_tables(database_type: str = "sqlite", database_url: str = "") -> str:
    """
    عرض جميع الجداول في قاعدة البيانات.

    Args:
        database_type: نوع قاعدة البيانات: "sqlite", "postgresql", "mysql"
        database_url: رابط قاعدة البيانات

    Returns:
        قائمة الجداول وأعمدتها
    """
    try:
        from sqlalchemy import create_engine, inspect

        if not database_url:
            if database_type == "sqlite":
                database_url = os.getenv("SQLITE_DB_PATH", "sqlite:///data.db")
            elif database_type == "postgresql":
                database_url = os.getenv("DATABASE_URL", "")
            elif database_type == "mysql":
                database_url = os.getenv("MYSQL_URL", "")

        engine = create_engine(database_url, pool_pre_ping=True)
        inspector = inspect(engine)
        tables = inspector.get_table_names()

        if not tables:
            return "📭 لا توجد جداول في قاعدة البيانات"

        output_lines = [f"📊 جداول قاعدة البيانات ({len(tables)} جدول):\n"]
        for table in tables:
            columns = inspector.get_columns(table)
            col_info = ", ".join(f"{c['name']} ({c['type']})" for c in columns)
            output_lines.append(f"  📋 {table}: {col_info}")

        return '\n'.join(output_lines)

    except Exception as e:
        return f"❌ خطأ في قراءة الجداول: {str(e)[:500]}"


# ---------------------------------------------------------- #
# رسوم بيانية (Plotly)
# ---------------------------------------------------------- #

@tool
def create_chart(
    chart_type: str,
    data: str,
    x_label: str = "X",
    y_label: str = "Y",
    title: str = "رسم بياني",
    output_path: str = "chart.html",
) -> str:
    """
    إنشاء رسم بياني تفاعلي باستخدام Plotly.

    Args:
        chart_type: نوع الرسم: "bar", "line", "pie", "scatter", "heatmap"
        data: بيانات JSON بتنسيق:
            - bar/line/scatter: {"categories": [...], "values": [...]}
            - pie: {"labels": [...], "values": [...]}
            - heatmap: {"x_labels": [...], "y_labels": [...], "data": [[...]]}
        x_label: تسمية المحور X
        y_label: تسمية المحور Y
        title: عنوان الرسم البياني
        output_path: مسار ملف الإخراج (HTML)

    Returns:
        تأكيد الإنشاء مع المسار
    """
    try:
        import plotly.express as px
        import plotly.graph_objects as go
        import pandas as pd
        import json

        chart_data = json.loads(data)

        if chart_type == "bar":
            df = pd.DataFrame({
                x_label: chart_data["categories"],
                y_label: chart_data["values"]
            })
            fig = px.bar(df, x=x_label, y=y_label, title=title)

        elif chart_type == "line":
            df = pd.DataFrame({
                x_label: chart_data["categories"],
                y_label: chart_data["values"]
            })
            fig = px.line(df, x=x_label, y=y_label, title=title, markers=True)

        elif chart_type == "pie":
            fig = px.pie(
                names=chart_data["labels"],
                values=chart_data["values"],
                title=title,
            )

        elif chart_type == "scatter":
            df = pd.DataFrame({
                x_label: chart_data["categories"],
                y_label: chart_data["values"]
            })
            fig = px.scatter(df, x=x_label, y=y_label, title=title,
                           trendline="ols" if len(chart_data["values"]) > 3 else None)

        elif chart_type == "heatmap":
            fig = go.Figure(data=go.Heatmap(
                z=chart_data["data"],
                x=chart_data.get("x_labels", []),
                y=chart_data.get("y_labels", []),
                colorscale="Viridis",
            ))
            fig.update_layout(title=title)

        else:
            return f"❌ نوع الرسم غير مدعوم: {chart_type}. الأنواع: bar, line, pie, scatter, heatmap"

        fig.write_html(output_path)
        return f"✅ تم إنشاء الرسم البياني: {output_path}\n   النوع: {chart_type}\n   العنوان: {title}"

    except json.JSONDecodeError:
        return "❌ خطأ في تنسيق البيانات — يجب أن تكون بصيغة JSON صحيحة"
    except Exception as e:
        return f"❌ خطأ في إنشاء الرسم: {str(e)[:500]}"


# ---------------------------------------------------------- #
# OCR (استخراج نص من صور)
# ---------------------------------------------------------- #

@tool
def extract_text_from_image(image_path: str, language: str = "ar+en") -> str:
    """
    استخراج النص من صورة باستخدام PaddleOCR.

    Args:
        image_path: مسار ملف الصورة
        language: لغة النص: "ar+en" (عربي+إنجليزي)، "en"، "ar"

    Returns:
        النص المستخرج من الصورة
    """
    try:
        if not os.path.exists(image_path):
            return f"❌ ملف الصورة غير موجود: {image_path}"

        from paddleocr import PaddleOCR

        ocr = PaddleOCR(use_angle_cls=True, lang=language.replace("+", "_"), show_log=False)
        results = ocr.ocr(image_path, cls=True)

        if not results or not results[0]:
            return f"⚠️ لم يتم العثور على نص في: {image_path}"

        extracted_texts = []
        for line in results[0]:
            text = line[1][0]  # النص المستخرج
            confidence = line[1][1]  # الثقة
            if confidence > 0.6:
                extracted_texts.append(text)

        full_text = "\n".join(extracted_texts)
        return f"📝 نص مستخرج من الصورة ({len(extracted_texts)} سطر):\n\n{full_text}"

    except ImportError:
        return (
            "❌ PaddleOCR غير مثبت. قم بتشغيل:\n"
            "  pip install paddleocr paddlepaddle"
        )
    except Exception as e:
        return f"❌ خطأ في OCR: {str(e)[:500]}"


@tool
def extract_tables_from_pdf(pdf_path: str, page_numbers: str = "") -> str:
    """
    استخراج الجداول من ملف PDF.

    Args:
        pdf_path: مسار ملف PDF
        page_numbers: أرقام الصفحات (مثل "1,2,3" أو "" لكل الصفحات)

    Returns:
        الجداول المستخرجة بتنسيق JSON
    """
    try:
        import pdfplumber
        import json

        pages = [int(p) - 1 for p in page_numbers.split(",")] if page_numbers else None

        with pdfplumber.open(pdf_path) as pdf:
            selected_pages = [pdf.pages[i] for i in pages] if pages else pdf.pages
            all_tables = []

            for i, page in enumerate(selected_pages):
                tables = page.extract_tables()
                for j, table in enumerate(tables):
                    if table:
                        # تحويل إلى قائمة dicts
                        if table:
                            headers = table[0]
                            rows = []
                            for row in table[1:]:
                                if any(cell for cell in row if cell is not None):
                                    row_dict = {}
                                    for k, header in enumerate(headers):
                                        row_dict[header or f"col_{k}"] = row[k] if k < len(row) else ""
                                    rows.append(row_dict)
                            all_tables.append({
                                "page": (pages[i] + 1 if pages else i + 1),
                                "table_index": j + 1,
                                "headers": [h for h in headers if h],
                                "rows": rows,
                                "row_count": len(rows),
                            })

            if not all_tables:
                return f"⚠️ لم يتم العثور على جداول في: {pdf_path}"

            output = f"📊 تم استخراج {len(all_tables)} جدول من: {pdf_path}\n\n"
            output += json.dumps(all_tables, ensure_ascii=False, indent=2, default=str)
            return output

    except ImportError:
        return "❌ pdfplumber غير مثبت. قم بتشغيل: pip install pdfplumber"
    except Exception as e:
        return f"❌ خطأ في استخراج الجداول: {str(e)[:500]}"


# ---------------------------------------------------------- #
# تحويل صوت لنص (Whisper)
# ---------------------------------------------------------- #

@tool
def transcribe_audio(audio_path: str, language: str = "", model_size: str = "base") -> str:
    """
    تحويل ملف صوتي إلى نص باستخدام Whisper.

    Args:
        audio_path: مسار الملف الصوتي (.mp3, .wav, .m4a, .ogg)
        language: كود اللغة (مثل "ar" للعربية، "en" للإنجليزية). اتركه فارغاً للاكتشاف التلقائي.
        model_size: حجم النموذج: "tiny", "base", "small", "medium", "large"

    Returns:
        النص المستخرج مع معلومات عن الملف
    """
    try:
        if not os.path.exists(audio_path):
            return f"❌ الملف الصوتي غير موجود: {audio_path}"

        from faster_whisper import WhisperModel

        model = WhisperModel(model_size, device="cpu", compute_type="int8")

        segments, info = model.transcribe(
            audio_path,
            language=language if language else None,
            beam_size=5,
        )

        detected_lang = info.language if info.language else "غير محدد"
        lang_prob = info.language_probability * 100

        texts = []
        full_duration = 0
        for segment in segments:
            texts.append(segment.text.strip())
            full_duration = max(full_duration, segment.end)

        if not texts:
            return f"⚠️ لم يتم العثور على نص في: {audio_path}"

        result = f"🎙️ النص المستخرج من: {audio_path}\n"
        result += f"   🌐 اللغة المكتشفة: {detected_lang} (دقة: {lang_prob:.1f}%)\n"
        result += f"   ⏱️ المدة: {full_duration:.1f} ثانية\n\n"
        result += "📝 النص:\n" + "\n".join(texts)

        if len(result) > 10000:
            result = result[:10000] + "\n... [تم اقتطاع النص]"

        return result

    except ImportError:
        return (
            "❌ faster-whisper غير مثبت. قم بتشغيل:\n"
            "  pip install faster-whisper"
        )
    except Exception as e:
        return f"❌ خطأ في التحويل: {str(e)[:500]}"


# ---------------------------------------------------------- #
# الترجمة (LibreTranslate)
# ---------------------------------------------------------- #

@tool
def translate_text(text: str, source_lang: str = "auto", target_lang: str = "ar") -> str:
    """
    ترجمة نص باستخدام LibreTranslate (مفتوح المصدر).

    Args:
        text: النص المراد ترجمته
        source_lang: لغة المصدر: "ar", "en", "fr", "de", "es", "auto"
        target_lang: لغة الهدف: "ar", "en", "fr", "de", "es"

    Returns:
        النص المترجم
    """
    try:
        import httpx

        base_url = os.getenv("LIBRETRANSLATE_URL", "https://libretranslate.de/translate")

        data = {
            "q": text,
            "source": source_lang,
            "target": target_lang,
        }

        with httpx.Client(timeout=30, follow_redirects=True) as client:
            response = client.post(base_url, json=data)
            response.raise_for_status()

        result = response.json()
        translated = result.get("translatedText", "")

        if not translated:
            return "❌ لم يتم الحصول على ترجمة"

        return f"🌐 الترجمة:\n   النص الأصلي: {text[:200]}\n   الترجمة: {translated}"

    except Exception as e:
        return f"❌ خطأ في الترجمة: {str(e)[:500]}"


# قائمة كل أدوات البيانات
DATA_TOOLS = [
    sql_query,
    list_database_tables,
    create_chart,
    extract_text_from_image,
    extract_tables_from_pdf,
    transcribe_audio,
    translate_text,
]
