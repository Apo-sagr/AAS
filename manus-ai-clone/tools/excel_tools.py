# ============================================================
# tools/excel_tools.py — أدوات قراءة وتحويل Excel و CSV
# ============================================================
"""
أدوات Excel و CSV:
- قراءة ملفات Excel (.xlsx, .xls) وعرض محتواها
- تحويل Excel إلى CSV أو JSON
- قراءة ملفات CSV وعرض محتواها
- تحويل CSV إلى JSON
- تحويل JSON إلى CSV
- استخراج أوراق محددة من Excel

تعتمد على: pandas, openpyxl
"""

from langchain_core.tools import tool
from typing import Optional
import logging
import os
import json

logger = logging.getLogger(__name__)


@tool
def read_excel_file(
    file_path: str,
    sheet_name: str = "",
    max_rows: int = 50,
) -> str:
    """
    قراءة ملف Excel وعرض محتواه بشكل جدولي.

    Args:
        file_path: مسار ملف Excel (.xlsx أو .xls)
        sheet_name: اسم الورقة المطلوبة (فارغ = الورقة الأولى)
        max_rows: الحد الأقصى لعدد الصفوف المعروضة (افتراضي 50)

    Returns:
        محتوى الملف منسّق كجدول نصي
    """
    try:
        if not os.path.exists(file_path):
            return f"❌ الملف غير موجود: {file_path}"

        import pandas as pd

        sheet = sheet_name if sheet_name else 0
        df = pd.read_excel(file_path, sheet_name=sheet)

        total_rows = len(df)
        total_cols = len(df.columns)

        # عرض محدود
        display_df = df.head(max_rows)

        lines = [
            f"✅ تم قراءة ملف Excel بنجاح!\n",
            f"📊 الإحصائيات: {total_rows} صف × {total_cols} عمود",
            f"📄 الورقة: {sheet_name or '(افتراضية)'}",
            f"📋 الأعمدة: {', '.join(str(c) for c in df.columns)}\n",
            f"{'─' * 60}",
        ]

        # عرض الجدول كنص
        table_str = display_df.to_string(index=True, max_colwidth=30)
        lines.append(table_str)

        if total_rows > max_rows:
            lines.append(f"\n... و {total_rows - max_rows} صف آخر غير معروض")

        return "\n".join(lines)

    except ImportError:
        return "❌ ثبّت: pip install pandas openpyxl"
    except Exception as e:
        logger.error(f"Excel read error: {e}")
        return f"❌ خطأ في قراءة Excel: {str(e)}"


@tool
def list_excel_sheets(file_path: str) -> str:
    """
    سرد جميع الأوراق (sheets) في ملف Excel.

    Args:
        file_path: مسار ملف Excel

    Returns:
        قائمة بأسماء الأوراق وأبعادها
    """
    try:
        if not os.path.exists(file_path):
            return f"❌ الملف غير موجود: {file_path}"

        import pandas as pd

        xl = pd.ExcelFile(file_path)
        lines = [f"✅ أوراق ملف Excel ({len(xl.sheet_names)}):\n"]

        for name in xl.sheet_names:
            df = pd.read_excel(file_path, sheet_name=name)
            lines.append(f"  📄 {name}: {len(df)} صف × {len(df.columns)} عمود")

        return "\n".join(lines)

    except ImportError:
        return "❌ ثبّت: pip install pandas openpyxl"
    except Exception as e:
        return f"❌ خطأ: {str(e)}"


@tool
def convert_excel_to_csv(
    file_path: str,
    sheet_name: str = "",
    output_path: str = "",
) -> str:
    """
    تحويل ورقة Excel إلى ملف CSV.

    Args:
        file_path: مسار ملف Excel
        sheet_name: اسم الورقة (فارغ = الأولى)
        output_path: مسار الإخراج (فارغ = نفس اسم الملف + .csv)

    Returns:
        مسار ملف CSV الناتج
    """
    try:
        if not os.path.exists(file_path):
            return f"❌ الملف غير موجود: {file_path}"

        import pandas as pd

        sheet = sheet_name if sheet_name else 0
        df = pd.read_excel(file_path, sheet_name=sheet)

        if not output_path:
            output_path = os.path.splitext(file_path)[0]
            if sheet_name:
                output_path += f"_{sheet_name}"
            output_path += ".csv"

        df.to_csv(output_path, index=False, encoding="utf-8-sig")

        return (
            f"✅ تم تحويل Excel إلى CSV!\n"
            f"📁 المسار: {output_path}\n"
            f"📊 {len(df)} صف × {len(df.columns)} عمود"
        )

    except ImportError:
        return "❌ ثبّت: pip install pandas openpyxl"
    except Exception as e:
        return f"❌ خطأ: {str(e)}"


@tool
def convert_excel_to_json(
    file_path: str,
    sheet_name: str = "",
    output_path: str = "",
    orient: str = "records",
) -> str:
    """
    تحويل ورقة Excel إلى ملف JSON.

    Args:
        file_path: مسار ملف Excel
        sheet_name: اسم الورقة (فارغ = الأولى)
        output_path: مسار الإخراج (فارغ = نفس اسم الملف + .json)
        orient: نمط JSON (records/columns/values/split)

    Returns:
        مسار ملف JSON الناتج + معاينة
    """
    try:
        if not os.path.exists(file_path):
            return f"❌ الملف غير موجود: {file_path}"

        import pandas as pd
        import json

        sheet = sheet_name if sheet_name else 0
        df = pd.read_excel(file_path, sheet_name=sheet)

        if not output_path:
            output_path = os.path.splitext(file_path)[0]
            if sheet_name:
                output_path += f"_{sheet_name}"
            output_path += ".json"

        json_str = df.to_json(orient=orient, force_ascii=False, indent=2)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(json_str)

        # معاينة (أول 500 حرف)
        preview = json_str[:500]
        if len(json_str) > 500:
            preview += "\n... (مقتطَع)"

        return (
            f"✅ تم تحويل Excel إلى JSON!\n"
            f"📁 المسار: {output_path}\n"
            f"📊 {len(df)} صف × {len(df.columns)} عمود\n"
            f"{'─' * 40}\n{preview}"
        )

    except ImportError:
        return "❌ ثبّت: pip install pandas openpyxl"
    except Exception as e:
        return f"❌ خطأ: {str(e)}"


@tool
def read_csv_file(
    file_path: str,
    delimiter: str = ",",
    max_rows: int = 50,
    encoding: str = "utf-8",
) -> str:
    """
    قراءة ملف CSV وعرض محتواه.

    Args:
        file_path: مسار ملف CSV
        delimiter: الفاصل (افتراضي ,)
        max_rows: الحد الأقصى للصفوف المعروضة
        encoding: ترميز الملف (افتراضي utf-8)

    Returns:
        محتوى CSV منسّق
    """
    try:
        if not os.path.exists(file_path):
            return f"❌ الملف غير موجود: {file_path}"

        import pandas as pd

        df = pd.read_csv(file_path, delimiter=delimiter, encoding=encoding)
        total_rows = len(df)
        display_df = df.head(max_rows)

        lines = [
            f"✅ تم قراءة CSV بنجاح!\n",
            f"📊 {total_rows} صف × {len(df.columns)} عمود",
            f"📋 الأعمدة: {', '.join(str(c) for c in df.columns)}\n",
            f"{'─' * 60}",
            display_df.to_string(index=True, max_colwidth=30),
        ]

        if total_rows > max_rows:
            lines.append(f"\n... و {total_rows - max_rows} صف آخر")

        return "\n".join(lines)

    except ImportError:
        return "❌ ثبّت: pip install pandas"
    except Exception as e:
        return f"❌ خطأ: {str(e)}"


@tool
def convert_csv_to_json(
    file_path: str,
    output_path: str = "",
    delimiter: str = ",",
) -> str:
    """
    تحويل ملف CSV إلى JSON.

    Args:
        file_path: مسار ملف CSV
        output_path: مسار الإخراج (فارغ = نفس الاسم + .json)
        delimiter: الفاصل

    Returns:
        مسار JSON الناتج + معاينة
    """
    try:
        if not os.path.exists(file_path):
            return f"❌ الملف غير موجود: {file_path}"

        import pandas as pd

        df = pd.read_csv(file_path, delimiter=delimiter)

        if not output_path:
            output_path = os.path.splitext(file_path)[0] + ".json"

        json_str = df.to_json(orient="records", force_ascii=False, indent=2)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(json_str)

        preview = json_str[:500]
        if len(json_str) > 500:
            preview += "\n... (مقتطَع)"

        return f"✅ CSV → JSON! المسار: {output_path}\n📊 {len(df)} سجل\n{'─'*40}\n{preview}"

    except ImportError:
        return "❌ ثبّت: pip install pandas"
    except Exception as e:
        return f"❌ خطأ: {str(e)}"


@tool
def convert_json_to_csv(
    file_path: str,
    output_path: str = "",
) -> str:
    """
    تحويل ملف JSON إلى CSV.

    Args:
        file_path: مسار ملف JSON
        output_path: مسار الإخراج (فارغ = نفس الاسم + .csv)

    Returns:
        مسار CSV الناتج
    """
    try:
        if not os.path.exists(file_path):
            return f"❌ الملف غير موجود: {file_path}"

        import pandas as pd
        import json

        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        df = pd.json_normalize(data) if isinstance(data, list) else pd.DataFrame([data])

        if not output_path:
            output_path = os.path.splitext(file_path)[0] + ".csv"

        df.to_csv(output_path, index=False, encoding="utf-8-sig")

        return f"✅ JSON → CSV! المسار: {output_path}\n📊 {len(df)} صف × {len(df.columns)} عمود"

    except ImportError:
        return "❌ ثبّت: pip install pandas"
    except Exception as e:
        return f"❌ خطأ: {str(e)}"


# تصدير قائمة الأدوات
EXCEL_TOOLS = [
    read_excel_file,
    list_excel_sheets,
    convert_excel_to_csv,
    convert_excel_to_json,
    read_csv_file,
    convert_csv_to_json,
    convert_json_to_csv,
]
