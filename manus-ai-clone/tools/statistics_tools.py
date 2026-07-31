# ============================================================
# tools/statistics_tools.py — أدوات الإحصاءات المتقدمة وتنظيف البيانات
# ============================================================
"""
أدوات الإحصاءات وتنظيف البيانات:
- حساب إحصاءات وصفية شاملة (متوسط، وسيط، انحراف معياري...)
- كشف القيم المفقودة والقيم الشاذة (outliers)
- تنظيف البيانات (إزالة التكرارات، ملء القيم الناقصة)
- تحليل الارتباط بين المتغيرات
- اختبارات إحصائية (t-test، chi-square)

تعتمد على: pandas, numpy, scipy
"""

from langchain_core.tools import tool
from typing import Optional
import logging
import os

logger = logging.getLogger(__name__)


@tool
def calculate_statistics(
    file_path: str,
    columns: str = "",
    sheet_name: str = "",
) -> str:
    """
    حساب إحصاءات وصفية شاملة لملف بيانات (CSV/Excel).

    Args:
        file_path: مسار الملف (CSV أو Excel)
        columns: أسماء الأعمدة مفصولة بفواصل (فارغ = الكل)
        sheet_name: اسم الورقة (لـ Excel فقط)

    Returns:
        جدول الإحصاءات الوصفية
    """
    try:
        if not os.path.exists(file_path):
            return f"❌ الملف غير موجود: {file_path}"

        import pandas as pd

        if file_path.endswith((".xlsx", ".xls")):
            df = pd.read_excel(file_path, sheet_name=sheet_name or 0)
        else:
            df = pd.read_csv(file_path)

        # فلترة الأعمدة إن حدّدت
        if columns:
            cols = [c.strip() for c in columns.split(",")]
            df = df[cols]

        # الإحصاءات الوصفية
        desc = df.describe(include="all").transpose()

        lines = [
            f"✅ الإحصاءات الوصفية\n",
            f"📊 الحجم: {len(df)} صف × {len(df.columns)} عمود\n",
            f"{'─' * 60}",
            desc.to_string(),
        ]

        # معلومات إضافية
        lines.append(f"\n{'─' * 60}")
        lines.append(f"📋 القيم الفريدة لكل عمود:")
        for col in df.columns:
            nunique = df[col].nunique()
            lines.append(f"  {col}: {nunique} قيمة فريدة")

        # القيم المفقودة
        missing = df.isnull().sum()
        if missing.any():
            lines.append(f"\n{'─' * 60}")
            lines.append(f"❓ القيم المفقودة:")
            for col, count in missing[missing > 0].items():
                pct = (count / len(df)) * 100
                lines.append(f"  {col}: {count} ({pct:.1f}%)")

        return "\n".join(lines)

    except ImportError:
        return "❌ ثبّت: pip install pandas numpy"
    except Exception as e:
        logger.error(f"Statistics error: {e}")
        return f"❌ خطأ: {str(e)}"


@tool
def detect_outliers(
    file_path: str,
    column: str,
    method: str = "iqr",
    sheet_name: str = "",
) -> str:
    """
    كشف القيم الشاذة (outliers) في عمود عددي.

    Args:
        file_path: مسار الملف
        column: اسم العمود العددي
        method: الطريقة (iqr/zscore). افتراضي iqr
        sheet_name: اسم الورقة (لـ Excel)

    Returns:
        عدد القيم الشاذة وتفاصيلها
    """
    try:
        if not os.path.exists(file_path):
            return f"❌ الملف غير موجود: {file_path}"

        import pandas as pd
        import numpy as np

        if file_path.endswith((".xlsx", ".xls")):
            df = pd.read_excel(file_path, sheet_name=sheet_name or 0)
        else:
            df = pd.read_csv(file_path)

        if column not in df.columns:
            return f"❌ العمود '{column}' غير موجود. الأعمدة: {list(df.columns)}"

        series = df[column].dropna()
        if not pd.api.types.is_numeric_dtype(series):
            return f"❌ العمود '{column}' ليس عدديًا."

        if method == "iqr":
            Q1 = series.quantile(0.25)
            Q3 = series.quantile(0.75)
            IQR = Q3 - Q1
            lower = Q1 - 1.5 * IQR
            upper = Q3 + 1.5 * IQR
            outliers = series[(series < lower) | (series > upper)]
            lines = [
                f"✅ كشف القيم الشاذة (طريقة IQR)\n",
                f"📊 العمود: {column}",
                f"📐 Q1 = {Q1:.4f}, Q3 = {Q3:.4f}, IQR = {IQR:.4f}",
                f"📉 الحد الأدنى: {lower:.4f}",
                f"📈 الحد الأعلى: {upper:.4f}",
                f"⚠️ عدد القيم الشاذة: {len(outliers)} من {len(series)} ({(len(outliers)/len(series))*100:.1f}%)",
            ]
            if len(outliers) > 0:
                lines.append(f"\nأمثلة على القيم الشاذة (أول 20):")
                lines.append(outliers.head(20).to_string())
        elif method == "zscore":
            from scipy import stats
            z_scores = np.abs(stats.zscore(series))
            threshold = float(os.getenv("OUTLIER_ZSCORE_THRESHOLD", "3"))
            outliers = series[z_scores > threshold]
            lines = [
                f"✅ كشف القيم الشاذة (طريقة Z-Score)\n",
                f"📊 العمود: {column}",
                f"📉 العتبة: Z > {threshold}",
                f"⚠️ عدد القيم الشاذة: {len(outliers)} من {len(series)} ({(len(outliers)/len(series))*100:.1f}%)",
            ]
            if len(outliers) > 0:
                lines.append(f"\nأمثلة:")
                lines.append(outliers.head(20).to_string())
        else:
            return f"❌ الطريقة '{method}' غير مدعومة. استخدم: iqr أو zscore"

        return "\n".join(lines)

    except ImportError:
        return "❌ ثبّت: pip install pandas numpy scipy"
    except Exception as e:
        return f"❌ خطأ: {str(e)}"


@tool
def clean_data(
    file_path: str,
    output_path: str = "",
    remove_duplicates: bool = True,
    fill_missing: str = "mean",
    drop_missing_threshold: float = 0.5,
    sheet_name: str = "",
) -> str:
    """
    تنظيف بيانات ملف (إزالة التكرارات، معالجة القيم المفقودة).

    Args:
        file_path: مسار الملف
        output_path: مسار الإخراج (فارغ = نفس الاسم + _cleaned)
        remove_duplicates: إزالة الصفوف المكررة (افتراضي True)
        fill_missing: طريقة ملء القيم الناقصة (mean/median/mode/drop). افتراضي mean
        drop_missing_threshold: نسبة النقص التي تُسقط عندها العمود (0-1)
        sheet_name: اسم الورقة

    Returns:
        تقرير التنظيف ومسار الملف الناتج
    """
    try:
        if not os.path.exists(file_path):
            return f"❌ الملف غير موجود: {file_path}"

        import pandas as pd
        import numpy as np

        is_excel = file_path.endswith((".xlsx", ".xls"))
        if is_excel:
            df = pd.read_excel(file_path, sheet_name=sheet_name or 0)
        else:
            df = pd.read_csv(file_path)

        original_rows = len(df)
        original_cols = len(df.columns)
        report = [f"✅ تقرير تنظيف البيانات\n", f"📊 الحجم الأصلي: {original_rows} صف × {original_cols} عمود\n"]

        # إسقاط الأعمدة ذات النسبة العالية من القيم المفقودة
        missing_pct = df.isnull().sum() / len(df)
        cols_to_drop = missing_pct[missing_pct > drop_missing_threshold].index.tolist()
        if cols_to_drop:
            df = df.drop(columns=cols_to_drop)
            report.append(f"🗑️ أُسقطت {len(cols_to_drop)} أعمدة (نقص > {drop_missing_threshold*100}%): {cols_to_drop}")

        # إزالة التكرارات
        if remove_duplicates:
            dup_count = df.duplicated().sum()
            if dup_count > 0:
                df = df.drop_duplicates()
                report.append(f"♻️ أُزيل {dup_count} صف مكرر")

        # معالجة القيم المفقودة
        missing_before = df.isnull().sum().sum()
        if missing_before > 0:
            if fill_missing == "drop":
                df = df.dropna()
                report.append(f"🗑️ أُسقطت الصفوف ذات القيم الناقصة (كانت {missing_before} قيمة)")
            elif fill_missing in ("mean", "median", "mode"):
                for col in df.columns:
                    if df[col].isnull().any():
                        if pd.api.types.is_numeric_dtype(df[col]):
                            if fill_missing == "mean":
                                df[col] = df[col].fillna(df[col].mean())
                            elif fill_missing == "median":
                                df[col] = df[col].fillna(df[col].median())
                        else:
                            mode_val = df[col].mode()
                            if len(mode_val) > 0:
                                df[col] = df[col].fillna(mode_val[0])
                report.append(f"🔧 مُلئت {missing_before} قيمة ناقصة بطريقة '{fill_missing}'")
            elif fill_missing == "none":
                report.append(f"⏭️ تُركت {missing_before} قيمة ناقصة كما هي")

        # مسار الإخراج
        if not output_path:
            base = os.path.splitext(file_path)[0]
            ext = ".xlsx" if is_excel else ".csv"
            output_path = f"{base}_cleaned{ext}"

        if is_excel:
            df.to_excel(output_path, index=False)
        else:
            df.to_csv(output_path, index=False, encoding="utf-8-sig")

        report.append(f"\n📊 الحجم النهائي: {len(df)} صف × {len(df.columns)} عمود")
        report.append(f"📁 الملف النظيف: {output_path}")
        report.append(f"📉 الفرق: {original_rows - len(df)} صف, {original_cols - len(df.columns)} عمود")

        return "\n".join(report)

    except ImportError:
        return "❌ ثبّت: pip install pandas numpy"
    except Exception as e:
        logger.error(f"Data cleaning error: {e}")
        return f"❌ خطأ: {str(e)}"


@tool
def correlation_analysis(
    file_path: str,
    method: str = "pearson",
    sheet_name: str = "",
) -> str:
    """
    تحليل الارتباط بين المتغيرات العددية.

    Args:
        file_path: مسار الملف
        method: طريقة الارتباط (pearson/spearman/kendall)
        sheet_name: اسم الورقة

    Returns:
        مصفوفة الارتباط
    """
    try:
        if not os.path.exists(file_path):
            return f"❌ الملف غير موجود: {file_path}"

        import pandas as pd

        if file_path.endswith((".xlsx", ".xls")):
            df = pd.read_excel(file_path, sheet_name=sheet_name or 0)
        else:
            df = pd.read_csv(file_path)

        # الأعمدة العددية فقط
        numeric_df = df.select_dtypes(include=["number"])
        if numeric_df.empty:
            return "❌ لا توجد أعمدة عددية للتحليل."

        corr = numeric_df.corr(method=method)

        lines = [
            f"✅ تحليل الارتباط ({method})\n",
            f"📊 الأعمدة العددية: {list(numeric_df.columns)}\n",
            f"{'─' * 60}",
            corr.round(4).to_string(),
            f"\n{'─' * 60}",
        ]

        # أقوى الارتباطات
        corr_pairs = []
        for i in range(len(corr.columns)):
            for j in range(i + 1, len(corr.columns)):
                val = corr.iloc[i, j]
                if not pd.isna(val):
                    corr_pairs.append((corr.columns[i], corr.columns[j], val))

        corr_pairs.sort(key=lambda x: abs(x[2]), reverse=True)
        lines.append("\n🔗 أقوى الارتباطات:")
        for col1, col2, val in corr_pairs[:10]:
            strength = "قوي" if abs(val) > 0.7 else "متوسط" if abs(val) > 0.4 else "ضعيف"
            direction = "موجب" if val > 0 else "سالب"
            lines.append(f"  {col1} ↔ {col2}: {val:.4f} ({strength} {direction})")

        return "\n".join(lines)

    except ImportError:
        return "❌ ثبّت: pip install pandas numpy"
    except Exception as e:
        return f"❌ خطأ: {str(e)}"


@tool
def hypothesis_test(
    file_path: str,
    column: str,
    test_type: str = "normality",
    column2: str = "",
    sheet_name: str = "",
) -> str:
    """
    إجراء اختبارات إحصائية.

    Args:
        file_path: مسار الملف
        column: العمود الأول
        test_type: نوع الاختبار (normality/ttest/chi2)
        column2: العمود الثاني (لـ ttest)
        sheet_name: اسم الورقة

    Returns:
        نتائج الاختبار الإحصائي
    """
    try:
        if not os.path.exists(file_path):
            return f"❌ الملف غير موجود: {file_path}"

        import pandas as pd
        import numpy as np
        from scipy import stats

        if file_path.endswith((".xlsx", ".xls")):
            df = pd.read_excel(file_path, sheet_name=sheet_name or 0)
        else:
            df = pd.read_csv(file_path)

        if column not in df.columns:
            return f"❌ العمود '{column}' غير موجود."

        data1 = df[column].dropna()

        if test_type == "normality":
            # اختبار Shapiro-Wilk للتوزيع الطبيعي
            if len(data1) > 5000:
                data1 = data1.sample(5000, random_state=42)
            stat, p_value = stats.shapiro(data1)
            result = "طبيعي التوزيع" if p_value > 0.05 else "غير طبيعي التوزيع"
            return (
                f"✅ اختبار التوزيع الطبيعي (Shapiro-Wilk)\n\n"
                f"📊 العمود: {column}\n"
                f"📈 إحصائية W: {stat:.6f}\n"
                f"📉 القيمة P: {p_value:.6f}\n"
                f"🎯 النتيجة: البيانات {result} (عتبة P=0.05)"
            )
        elif test_type == "ttest":
            if column2 not in df.columns:
                return f"❌ العمود الثاني '{column2}' غير موجود."
            data2 = df[column2].dropna()
            stat, p_value = stats.ttest_ind(data1, data2, nan_policy="omit")
            result = "يوجد فرق معنوي" if p_value < 0.05 else "لا يوجد فرق معنوي"
            return (
                f"✅ اختبار T المستقل\n\n"
                f"📊 {column}: متوسط={data1.mean():.4f}\n"
                f"📊 {column2}: متوسط={data2.mean():.4f}\n"
                f"📈 إحصائية T: {stat:.6f}\n"
                f"📉 القيمة P: {p_value:.6f}\n"
                f"🎯 النتيجة: {result}"
            )
        elif test_type == "chi2":
            if column2 not in df.columns:
                return f"❌ لاختبار Chi-Square حدّد column2."
            contingency = pd.crosstab(df[column], df[column2])
            stat, p_value, dof, expected = stats.chi2_contingency(contingency)
            result = "توجد علاقة معنوية" if p_value < 0.05 else "لا توجد علاقة معنوية"
            return (
                f"✅ اختبار Chi-Square\n\n"
                f"📊 {column} × {column2}\n"
                f"📈 إحصائية Chi²: {stat:.6f}\n"
                f"📉 القيمة P: {p_value:.6f}\n"
                f"🔢 درجات الحرية: {dof}\n"
                f"🎯 النتيجة: {result}"
            )
        else:
            return f"❌ نوع الاختبار '{test_type}' غير مدعوم. استخدم: normality/ttest/chi2"

    except ImportError:
        return "❌ ثبّت: pip install pandas scipy"
    except Exception as e:
        return f"❌ خطأ: {str(e)}"


# تصدير قائمة الأدوات
STATISTICS_TOOLS = [
    calculate_statistics,
    detect_outliers,
    clean_data,
    correlation_analysis,
    hypothesis_test,
]
