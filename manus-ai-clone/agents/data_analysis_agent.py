# ============================================================
# agents/data_analysis_agent.py — وكيل تحليل البيانات
# ============================================================
"""
وكيل تحليل البيانات (Data Analysis Agent)
==========================================
يقوم بـ:
1. قراءة البيانات من ملفات CSV, Excel, JSON, SQL
2. تحليل إحصائي شامل
3. إنشاء رسوم بيانية تفاعلية
4. توليد تقارير بيانات
5. اكتشاف الأنماط والشذوذ
"""

from __future__ import annotations
import logging
import os
import json
import subprocess
from typing import List, Dict, Any, Optional
from .base_agent import BaseAgent

logger = logging.getLogger(__name__)


class DataAnalysisAgent(BaseAgent):
    """
    وكيل تحليل البيانات
    --------------------
    يحلل البيانات وينشئ رسوم بيانية وتقارير
    """

    def __init__(
        self,
        model_name: Optional[str] = None,
        base_url: Optional[str] = None,
        api_key: Optional[str] = None,
        temperature: float = 0.1,
        max_tokens: int = 8000,
        provider: str = "",
    ):
        super().__init__(model_name, base_url, api_key, temperature, max_tokens, provider)
        self.name = "DataAnalysisAgent"
        self.description = "وكيل تحليل البيانات — يقرأ، يحلل، ويرسم البيانات"

    def run(self, task: str, data_source: str = "", context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        تشغيل مهمة تحليل البيانات.

        Args:
            task: وصف مهمة التحليل (مثل "حلل بيانات المبيعات")
            data_source: مسار ملف البيانات أو استعلام SQL
            context: سياق إضافي

        Returns:
            نتائج التحليل مع الرسوم البيانية
        """
        logger.info(f"📊 بدء تحليل البيانات: {task[:100]}...")

        result = {
            "agent": self.name,
            "task": task,
            "data_source": data_source,
            "is_complete": False,
            "files_created": [],
            "charts": [],
            "insights": [],
        }

        try:
            # الخطوة 1: تحميل البيانات
            data_info = self._load_data(data_source)
            result["data_info"] = data_info

            if data_info.get("error"):
                result["error"] = data_info["error"]
                return result

            # الخطوة 2: تحليل أولي
            analysis = self._analyze_data(data_source, data_info)
            result["analysis"] = analysis

            # الخطوة 3: توليد كود تحليل متقدم
            analysis_code = self._generate_analysis_code(task, data_info)

            # الخطوة 4: تنفيذ التحليل
            execution_result = self._execute_analysis(analysis_code, data_source)
            result["execution_result"] = execution_result

            # الخطوة 5: توليد تقرير
            report = self._generate_report(task, data_info, analysis, execution_result)
            result["report"] = report
            result["is_complete"] = True

        except Exception as e:
            logger.error(f"خطأ في تحليل البيانات: {e}")
            result["error"] = str(e)

        return result

    def _load_data(self, data_source: str) -> Dict[str, Any]:
        """تحميل البيانات من مصدر مختلف"""
        if not data_source:
            return {"error": "لم يتم تحديد مصدر البيانات"}

        try:
            import pandas as pd

            # تحليل نوع الملف
            ext = os.path.splitext(data_source)[1].lower()

            if ext in (".csv", ".tsv"):
                sep = "\t" if ext == ".tsv" else ","
                df = pd.read_csv(data_source, sep=sep, encoding="utf-8-sig", on_bad_lines="skip")
            elif ext in (".xlsx", ".xls"):
                df = pd.read_excel(data_source)
            elif ext == ".json":
                df = pd.read_json(data_source)
            elif ext == ".parquet":
                df = pd.read_parquet(data_source)
            elif ext == ".sql" or data_source.lower().startswith("select"):
                # استعلام SQL
                from sqlalchemy import create_engine, text
                db_url = os.getenv("DATABASE_URL", "sqlite:///data.db")
                engine = create_engine(db_url)
                with engine.connect() as conn:
                    df = pd.read_sql(text(data_source), conn)
            else:
                return {"error": f"صيغة غير مدعومة: {ext}"}

            info = {
                "type": ext or "sql",
                "shape": list(df.shape),
                "rows": df.shape[0],
                "columns": df.shape[1],
                "column_names": list(df.columns),
                "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
                "head": df.head(5).to_dict("records"),
                "describe": df.describe().to_dict(),
                "null_counts": df.isnull().sum().to_dict(),
            }

            return info

        except Exception as e:
            return {"error": f"فشل تحميل البيانات: {str(e)[:500]}"}

    def _analyze_data(self, data_source: str, data_info: Dict[str, Any]) -> Dict[str, Any]:
        """تحليل أولي للبيانات"""
        try:
            import pandas as pd
            import json

            # تحميل البيانات مجدداً للتحليل
            ext = os.path.splitext(data_source)[1].lower()
            if ext == ".csv":
                df = pd.read_csv(data_source, encoding="utf-8-sig", on_bad_lines="skip")
            elif ext in (".xlsx", ".xls"):
                df = pd.read_excel(data_source)
            elif ext == ".json":
                df = pd.read_json(data_source)
            else:
                return {}

            analysis = {}

            # تحليل كل عمود رقمي
            numeric_cols = df.select_dtypes(include=["number"]).columns
            for col in numeric_cols:
                analysis[col] = {
                    "mean": float(df[col].mean()) if not df[col].isnull().all() else None,
                    "median": float(df[col].median()) if not df[col].isnull().all() else None,
                    "std": float(df[col].std()) if not df[col].isnull().all() else None,
                    "min": float(df[col].min()) if not df[col].isnull().all() else None,
                    "max": float(df[col].max()) if not df[col].isnull().all() else None,
                    "unique": int(df[col].nunique()),
                }

            # تحليل الأعمدة النصية
            text_cols = df.select_dtypes(include=["object"]).columns
            for col in text_cols:
                if df[col].nunique() < 50:  # أعمدة فئوية فقط
                    analysis[col] = {
                        "type": "categorical",
                        "unique_values": int(df[col].nunique()),
                        "top_5": df[col].value_counts().head(5).to_dict(),
                    }

            return analysis

        except Exception as e:
            logger.warning(f"فشل التحليل الأولي: {e}")
            return {}

    def _generate_analysis_code(self, task: str, data_info: Dict[str, Any]) -> str:
        """توليد كود Python للتحليل المتقدم"""
        prompt = (
            f"أنت محلل بيانات محترف. بناءً على المهمة التالية ومعلومات البيانات:\n\n"
            f"المهمة: {task}\n"
            f"الأعمدة: {', '.join(data_info.get('column_names', []))}\n"
            f"عدد الصفوف: {data_info.get('rows', 'N/A')}\n"
            f"أنواع البيانات: {json.dumps(data_info.get('dtypes', {}), ensure_ascii=False)}\n\n"
            f"اكتب كود Python كامل باستخدام Pandas و Plotly و Seaborn يقوم بـ:\n"
            f"1. تحليل شامل للبيانات\n"
            f"2. إنشاء رسوم بيانية (بار، خط، دائري)\n"
            f"3. اكتشاف الأنماط والشذوذ\n"
            f"4. طباعة النتائج بالغة العربية\n\n"
            f"احفظ الرسوم في مجلد /tmp/charts/ وحفظ النتائج في /tmp/analysis_results.json"
        )

        response = self._invoke_llm(prompt, max_tokens=4000)
        return response

    def _execute_analysis(self, code: str, data_source: str) -> Dict[str, Any]:
        """تنفيذ كود التحليل"""
        try:
            # تجهيز بيئة التنفيذ
            sandbox_dir = "/tmp/manus_data_sandbox"
            os.makedirs(sandbox_dir, exist_ok=True)
            os.makedirs("/tmp/charts", exist_ok=True)

            # كتابة الكود
            code_path = os.path.join(sandbox_dir, "analysis.py")
            with open(code_path, "w", encoding="utf-8") as f:
                f.write(code)

            # تنفيذ
            proc = subprocess.run(
                ["python3", code_path],
                capture_output=True,
                text=True,
                timeout=120,
                cwd=sandbox_dir,
                env={**os.environ, "PYTHONPATH": sandbox_dir},
            )

            result = {
                "stdout": proc.stdout[-3000:] if proc.stdout else "",
                "stderr": proc.stderr[-1000:] if proc.stderr else "",
                "returncode": proc.returncode,
            }

            # قراءة الرسوم المُنشأة
            charts_dir = "/tmp/charts"
            if os.path.exists(charts_dir):
                charts = [f for f in os.listdir(charts_dir) if f.endswith((".html", ".png"))]
                result["charts"] = [os.path.join(charts_dir, c) for c in charts]

            # قراءة النتائج
            results_file = "/tmp/analysis_results.json"
            if os.path.exists(results_file):
                with open(results_file, "r", encoding="utf-8") as f:
                    result["analysis_data"] = json.load(f)

            return result

        except subprocess.TimeoutExpired:
            return {"error": "انتهت مهلة التحليل"}
        except Exception as e:
            return {"error": str(e)}

    def _generate_report(
        self, task: str, data_info: Dict[str, Any], analysis: Dict[str, Any], execution: Dict[str, Any]
    ) -> str:
        """توليد تقرير التحليل"""
        prompt = (
            f"أنت محلل بيانات. اكتب تقرير تحليل شامل بناءً على:\n\n"
            f"المهمة: {task}\n"
            f"معلومات البيانات:\n- الأعمدة: {', '.join(data_info.get('column_names', []))}\n- الصفوف: {data_info.get('rows', 'N/A')}\n"
            f"التحليل: {json.dumps(analysis, ensure_ascii=False)[:2000]}\n"
            f"نتائج التنفيذ: {execution.get('stdout', '')[:2000]}\n\n"
            f"اكتب التقرير بالعربية بتنسيق:\n"
            f"1. ملخص تنفيذي\n2. النتائج الرئيسية\n3. الرسوم البيانية\n4. التوصيات"
        )

        try:
            report = self._invoke_llm(prompt, max_tokens=3000)
            return report
        except Exception:
            return "فشل في توليد التقرير"
