# ============================================================
# tools/rag_evaluator.py — أداة تقييم جودة RAG باستخدام Ragas
# ============================================================
"""
أداة تقييم نظام RAG:
- تقييم جودة الاسترجاع (retrieval quality)
- تقييم دقة الإجابات (faithfulness)
- تقييم مدى صلة المحتوى المسترجع (context relevance)
- تقييم شمولية الإجابة (answer relevancy)

المصدر المفتوح: Ragas (RAG Assessment)
الرخصة: Apache 2.0
الرابط: https://github.com/explodinggradients/ragas

القياسات (Metrics):
- faithfulness: مدى وفاء الإجابة للسياق المسترجع (لا تهلوس)
- answer_relevancy: مدى صلة الإجابة بالسؤال
- context_precision: دقة المسترجع في اختيار السياق المناسب
- context_recall: شمولية المسترجع في جلب كل السياق اللازم
"""

from langchain_core.tools import tool
from typing import Optional
import logging
import os
import json

logger = logging.getLogger(__name__)


@tool
def evaluate_rag_quality(
    questions_json: str,
    answers_json: str,
    contexts_json: str,
    ground_truths_json: str = "",
    metrics: str = "all",
) -> str:
    """
    تقييم جودة نظام RAG باستخدام Ragas.

    Args:
        questions_json: قائمة الأسئلة بصيغة JSON (مثل ["سؤال1", "سؤال2"])
        answers_json: قائمة الإجابات بصيغة JSON
        contexts_json: قائمة السياقات المسترجعة بصيغة JSON (قائمة قوائم)
        ground_truths_json: الإجابات المرجعية بصيغة JSON (اختياري)
        metrics: القياسات المطلوبة (all/faithfulness/answer_relevancy/
                 context_precision/context_recall). افتراضي all

    Returns:
        تقرير التقييم مع الدرجات
    """
    try:
        from ragas import evaluate
        from ragas.metrics import (
            faithfulness,
            answer_relevancy,
            context_precision,
            context_recall,
        )
        from datasets import Dataset
        import numpy as np

        # تحليل JSON
        questions = json.loads(questions_json)
        answers = json.loads(answers_json)
        contexts = json.loads(contexts_json)

        # التحقق من الأطوال
        n = len(questions)
        if len(answers) != n or len(contexts) != n:
            return (
                f"❌ عدم تطابق في الأطوال:\n"
                f"  أسئلة: {n}, إجابات: {len(answers)}, سياقات: {len(contexts)}\n"
                f"  يجب أن تتطابق جميعها."
            )

        # بناء بيانات التقييم
        eval_data = {
            "question": questions,
            "answer": answers,
            "contexts": contexts,
        }

        if ground_truths_json:
            ground_truths = json.loads(ground_truths_json)
            if len(ground_truths) == n:
                eval_data["ground_truth"] = ground_truths

        dataset = Dataset.from_dict(eval_data)

        # اختيار القياسات
        metric_map = {
            "faithfulness": faithfulness,
            "answer_relevancy": answer_relevancy,
            "context_precision": context_precision,
            "context_recall": context_recall,
        }

        if metrics == "all":
            selected = list(metric_map.values())
            # context_recall يتطلب ground_truth
            if "ground_truth" not in eval_data:
                selected = [metric_map["faithfulness"], metric_map["answer_relevancy"]]
        else:
            selected = []
            for m in metrics.split(","):
                m = m.strip()
                if m in metric_map:
                    if m == "context_recall" and "ground_truth" not in eval_data:
                        continue
                    selected.append(metric_map[m])

        if not selected:
            return "❌ لا توجد قياسات صالحة. تأكّد من المدخلات."

        # تشغيل التقييم
        results = evaluate(dataset, metrics=selected)

        # تنسيق النتائج
        lines = ["✅ تقرير تقييم RAG (Ragas)\n", f"📊 عدد الأمثلة: {n}\n", f"{'─' * 50}"]

        scores = {}
        for metric_name, metric_obj in metric_map.items():
            val = results.get(metric_name)
            if val is not None:
                if isinstance(val, (int, float)):
                    score = float(val)
                    scores[metric_name] = score
                    bar = "█" * int(score * 20) + "░" * (20 - int(score * 20))
                    lines.append(f"  {metric_name:.<30} {score:.4f} [{bar}]")

        # الدرجة الإجمالية
        if scores:
            overall = sum(scores.values()) / len(scores)
            lines.append(f"\n  {'الدرجة الإجمالية':.<30} {overall:.4f}")
            lines.append(f"\n💡 التفسير:")
            for name, score in scores.items():
                if score >= 0.8:
                    quality = "ممتاز ✅"
                elif score >= 0.6:
                    quality = "جيد ⚠️"
                elif score >= 0.4:
                    quality = "متوسط ⚠️"
                else:
                    quality = "ضعيف ❌"
                lines.append(f"  {name}: {quality}")

            lines.append(f"\n📝 توصيات:")
            if scores.get("faithfulness", 1.0) < 0.7:
                lines.append("  • تحسين الـ Prompt لتقليل الهلوسة (faithfulness منخفض)")
            if scores.get("answer_relevancy", 1.0) < 0.7:
                lines.append("  • تحسين صلة الإجابات (answer_relevancy منخفض)")
            if scores.get("context_precision", 1.0) < 0.7:
                lines.append("  • تحسين دقة الاسترجاع — قد يحتاج إعادة ترتيب (reranking)")
            if scores.get("context_recall", 1.0) < 0.7:
                lines.append("  • زيادة عدد المستندات المسترجعة (context_recall منخفض)")

        return "\n".join(lines)

    except ImportError as e:
        return (
            f"❌ مكتبة Ragas غير مثبّتة أو ناقصة.\n"
            f"ثبّت: pip install ragas datasets\n"
            f"التفاصيل: {str(e)}"
        )
    except Exception as e:
        logger.error(f"RAG evaluation error: {e}")
        return f"❌ خطأ في التقييم: {str(e)}"


@tool
def evaluate_single_rag_response(
    question: str,
    answer: str,
    context: str,
    ground_truth: str = "",
) -> str:
    """
    تقييم إجابة RAG واحدة (سهلة الاستخدام — تحوّل المدخلات تلقائيًا).

    Args:
        question: السؤال
        answer: الإجابة المُولّدة
        context: السياق المسترجع (نص واحد أو عدة فقرات)
        ground_truth: الإجابة المرجعية (اختياري)

    Returns:
        تقرير التقييم
    """
    try:
        # تحويل السياق إلى قائمة
        contexts = [[context]]

        # بناء JSON
        questions_json = json.dumps([question], ensure_ascii=False)
        answers_json = json.dumps([answer], ensure_ascii=False)
        contexts_json = json.dumps(contexts, ensure_ascii=False)
        ground_truths_json = json.dumps([ground_truth], ensure_ascii=False) if ground_truth else ""

        metrics = "all" if ground_truth else "faithfulness,answer_relevancy,context_precision"

        return evaluate_rag_quality.invoke({
            "questions_json": questions_json,
            "answers_json": answers_json,
            "contexts_json": contexts_json,
            "ground_truths_json": ground_truths_json,
            "metrics": metrics,
        })

    except Exception as e:
        return f"❌ خطأ: {str(e)}"


@tool
def generate_rag_test_dataset(
    documents_json: str,
    num_questions: int = 5,
    question_type: str = "factual",
) -> str:
    """
    توليد مجموعة بيانات اختبار لنظام RAG من المستندات (تتطلب LLM).

    Args:
        documents_json: قائمة المستندات بصيغة JSON
        num_questions: عدد الأسئلة المطلوب توليدها
        question_type: نوع الأسئلة (factual/reasoning/mixed)

    Returns:
        مجموعة الأسئلة والإجابات المرجعية بصيغة JSON
    """
    try:
        import httpx

        documents = json.loads(documents_json)
        if not isinstance(documents, list):
            documents = [documents]

        lm_studio_url = os.getenv("LM_STUDIO_URL", "http://localhost:1234/v1")
        model = os.getenv("LM_STUDIO_MODEL", "local-model")

        # دمج المستندات
        combined = "\n\n---\n\n".join(documents[:5])  # حد 5 مستندات
        combined = combined[:8000]  # حد الحجم

        prompt = (
            f"من المستندات التالية، ولّد {num_questions} أسئلة من نوع '{question_type}' "
            f"مع إجاباتها المرجعية. أعد النتيجة بصيغة JSON:\n"
            f'{{"questions": [...], "ground_truths": [...]}}\n\n'
            f"المستندات:\n{combined}"
        )

        response = httpx.post(
            f"{lm_studio_url}/chat/completions",
            json={
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.5,
                "max_tokens": 2000,
            },
            timeout=120,
        )
        response.raise_for_status()
        result = response.json()["choices"][0]["message"]["content"]

        # محاولة استخراج JSON
        try:
            # البحث عن JSON في النص
            start = result.find("{")
            end = result.rfind("}") + 1
            if start >= 0 and end > start:
                parsed = json.loads(result[start:end])
                return (
                    f"✅ تم توليد مجموعة اختبار!\n"
                    f"📊 {len(parsed.get('questions', []))} سؤال\n"
                    f"{'─' * 40}\n{json.dumps(parsed, ensure_ascii=False, indent=2)}"
                )
        except json.JSONDecodeError:
            pass

        return f"⚠️ تم توليد الأسئلة لكن بصيغة غير JSON:\n{result}"

    except ImportError:
        return "❌ مطلوب httpx: pip install httpx"
    except Exception as e:
        return f"❌ خطأ: {str(e)}"


# تصدير قائمة الأدوات
RAG_EVALUATOR_TOOLS = [
    evaluate_rag_quality,
    evaluate_single_rag_response,
    generate_rag_test_dataset,
]
