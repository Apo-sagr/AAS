# ============================================================
# chainlit_app.py — واجهة Chainlit التفاعلية لـ Manus AI Clone
# ============================================================
"""
واجهة Chainlit احترافية
=======================
تشغيل: chainlit run chainlit_app.py --port 8000
"""

import os
import sys
import logging

# التأكد من إضافة مسار المشروع
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# استيراد Chainlit
try:
    import chainlit as cl
    HAS_CHAINLIT = True
except ImportError:
    HAS_CHAINLIT = False
    logging.getLogger(__name__).warning("chainlit غير مثبت. قم بتثبيته: pip install chainlit")

from agents.coordinator import MultiAgentCoordinator
from agents.deep_research_agent import DeepResearchAgent
from agents.code_agent import CodeAgent
from agents.data_analysis_agent import DataAnalysisAgent
from agents.memory_agent import MemoryAgent
from modules.monitoring import monitor


logger = logging.getLogger(__name__)

# ============================================================
# Chainlit Configuration
# ============================================================

@cl.set_chat_profiles
async def chat_profile():
    """ملفات المحادثة (اختيار نوع الوكيل)"""
    if not HAS_CHAINLIT:
        return

    return [
        cl.ChatProfile(
            name="عام",
            markdown_description=(
                "الوكيل العام يقوم بمهام متنوعة: بحث، تحليل، برمجة، وأمن سيبراني.\n"
                "يستخدم جميع الوكلاء والأدوات المتاحة."
            ),
        ),
        cl.ChatProfile(
            name="بحث عميق",
            markdown_description=(
                "وكيل البحث العميق يقوم ببحث شامل ومتعمق في أي موضوع.\n"
                "يجمع المعلومات من مصادر متعددة ويُنتج تقريراً منظّماً."
            ),
        ),
        cl.ChatProfile(
            name="برمجة",
            markdown_description=(
                "وكيل البرمجة يكتب ويُصلح ويُراجع الكود.\n"
                "يدعم Python, JavaScript, Go, Rust وغيرها."
            ),
        ),
        cl.ChatProfile(
            name="تحليل بيانات",
            markdown_description=(
                "وكيل تحليل البيانات يقرأ، يحلل، ويرسم البيانات.\n"
                "يدعم CSV, Excel, JSON, SQL."
            ),
        ),
        cl.ChatProfile(
            name="أمن سيبراني",
            markdown_description=(
                "وكلاء الأمن السيبراني المتخصصون:\n"
                "- اختبار اختراق\n- تدقيق كود\n- هندسة عكسية\n- فحص تطبيقات الهاتف"
            ),
        ),
    ]


@cl.on_chat_start
async def on_chat_start():
    """بداية المحادثة"""
    if not HAS_CHAINLIT:
        return

    # إنشاء المنسق
    coordinator = MultiAgentCoordinator()
    cl.user_session.set("coordinator", coordinator)

    # إنشاء الوكلاء الجدد
    deep_research = DeepResearchAgent()
    code_agent = CodeAgent()
    data_analysis = DataAnalysisAgent()
    memory_agent = MemoryAgent()

    cl.user_session.set("deep_research", deep_research)
    cl.user_session.set("code_agent", code_agent)
    cl.user_session.set("data_analysis", data_analysis)
    cl.user_session.set("memory_agent", memory_agent)

    # رسالة ترحيب
    await cl.Message(
        content=(
            "🤖 **مرحباً! أنا Manus AI Clone v2.0**\n\n"
            "وكيل ذكي مستقل قادر على:\n"
            "- 🔍 البحث العميق على الويب\n"
            "- 💻 كتابة ومراجعة الكود\n"
            "- 📊 تحليل البيانات وإنشاء الرسوم\n"
            "- 🔐 اختبار الاختراق والأمن السيبراني\n"
            "- 📧 إرسال البريد والبرقيات\n"
            "- 🧠 تذكر المعلومات بين الجلسات\n\n"
            "اختر نوع المحادثة من الأعلى أو اكتب مهمتك مباشرة."
        ),
    ).send()

    # إضافة أزرار اقتراحية
    await cl.Message(
        content=(
            "💡 أمثلة على ما يمكنني فعله:\n"
            "- ابحث عن أحدث تقنيات الذكاء الاصطناعي في 2026\n"
            "- اكتب سكربت Python لتنظيم الملفات\n"
            "- حلل ملف CSV وأعد تقريراً\n"
            "- افحص موقع example.com للثغرات"
        ),
    ).send()


@cl.on_message
async def on_message(message: cl.Message):
    """معالجة رسالة المستخدم"""
    if not HAS_CHAINLIT:
        return

    coordinator = cl.user_session.get("coordinator")
    if not coordinator:
        await cl.Message(content="❌ لم يتم تهيئة المنسق").send()
        return

    # تحديد نوع المحادثة
    chat_profile = cl.user_session.get("chat_profile", "عام")

    # إنشاء خطوة تتبّع
    async with cl.Step(name="تخطيط") as step:
        step.input = message.content
        await step.update()

    # إظهار أن الوكيل يعمل
    response_message = cl.Message(content="")
    await response_message.send()

    try:
        # توجيه المهمة بناءً على نوع المحادثة
        with monitor.trace_task(f"chat_{chat_profile}"):
            if chat_profile == "بحث عميق":
                result = await _run_deep_research(message.content)
            elif chat_profile == "برمجة":
                result = await _run_code_agent(message.content)
            elif chat_profile == "تحليل بيانات":
                result = await _run_data_analysis(message.content)
            elif chat_profile == "أمن سيبراني":
                result = await _run_security(message.content, coordinator)
            else:
                # الوكيل العام
                result = await _run_general(message.content, coordinator)

            response_message.content = result

    except Exception as e:
        logger.error(f"خطأ في معالجة الرسالة: {e}")
        response_message.content = f"❌ حدث خطأ: {str(e)[:500]}"

    await response_message.update()
    monitor.record_success()


async def _run_general(task: str, coordinator) -> str:
    """تشغيل الوكيل العام"""
    step = cl.Step(name="تنفيذ المهمة")
    await step.start()

    # استخدام Coordinator
    result = coordinator.run(task, max_iterations=15)

    await step.end()

    # تنسيق النتيجة
    if isinstance(result, dict):
        answer = result.get("final_answer", "")
        log = result.get("execution_log", [])

        if log:
            log_text = "\n".join([f"  • {entry}" for entry in log[-5:]])
            answer += f"\n\n**سجل التنفيذ:**\n{log_text}"

        return answer
    else:
        return str(result)


async def _run_deep_research(topic: str) -> str:
    """تشغيل وكيل البحث العميق"""
    step = cl.Step(name="بحث عميق")
    await step.start()

    agent = cl.user_session.get("deep_research")
    if not agent:
        agent = DeepResearchAgent()
        cl.user_session.set("deep_research", agent)

    result = agent.run(topic, depth="comprehensive")
    await step.end()

    return result.get("report", "فشل في إجراء البحث")


async def _run_code_agent(task: str) -> str:
    """تشغيل وكيل البرمجة"""
    step = cl.Step(name="برمجة")
    await step.start()

    agent = cl.user_session.get("code_agent")
    if not agent:
        agent = CodeAgent()
        cl.user_session.set("code_agent", agent)

    result = agent.run(task)
    await step.end()

    # تنسيق النتيجة
    lines = [result.get("code", "لم يتم توليد كود")]
    if result.get("code_review"):
        lines.append(f"\n**مراجعة الكود:**\n{result['code_review']}")
    if result.get("documentation"):
        lines.append(f"\n**التوثيق:**\n{result['documentation']}")
    if result.get("execution_output"):
        lines.append(f"\n**نتيجة التنفيذ:**\n{result['execution_output']}")

    return "\n".join(lines)


async def _run_data_analysis(task: str) -> str:
    """تشغيل وكيل تحليل البيانات"""
    step = cl.Step(name="تحليل بيانات")
    await step.start()

    agent = cl.user_session.get("data_analysis")
    if not agent:
        agent = DataAnalysisAgent()
        cl.user_session.set("data_analysis", agent)

    result = agent.run(task)
    await step.end()

    return result.get("report", result.get("execution_result", {}).get("stdout", "لم يتم الحصول على نتائج"))


async def _run_security(task: str, coordinator) -> str:
    """تشغيل الوكلاء الأمنيين"""
    step = cl.Step(name="أمن سيبراني")
    await step.start()

    result = coordinator.run(task, max_iterations=15)
    await step.end()

    if isinstance(result, dict):
        return result.get("final_answer", str(result))
    return str(result)


# ============================================================
# تشغيل مباشر
# ============================================================

if __name__ == "__main__":
    import subprocess
    print("🚀 تشغيل واجهة Chainlit...")
    subprocess.run([sys.executable, "-m", "chainlit", "run", __file__, "--port", "8000"])
