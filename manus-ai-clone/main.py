"""
Main Entry Point — نقطة الدخول الرئيسية
========================================
تشغيل الوكيل من سطر الأوامر أو برمجياً.

الاستخدام:
    python main.py "ابحث عن أحدث أخبار الذكاء الاصطناعي"
    python main.py --interactive
    python main.py --api
    python main.py --ui
"""

from __future__ import annotations

import argparse
import asyncio
import logging
import sys
from typing import Optional

# إعداد التسجيل
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("manus-clone")


def run_task_cli(goal: str, max_iterations: int = 20) -> dict:
    """تشغيل مهمة من سطر الأوامر"""
    from agents.coordinator import MultiAgentCoordinator
    from tools import ALL_TOOLS

    logger.info(f"بدء المهمة: {goal}")
    logger.info(f"الأدوات المتاحة: {len(ALL_TOOLS)}")

    coordinator = MultiAgentCoordinator()
    result = coordinator.run(goal, max_iterations=max_iterations)

    logger.info(f"اكتملت المهمة. الإجراءات: {len(result.get('execution_log', []))}")
    return result


def run_interactive():
    """وضع تفاعلي"""
    print("\n" + "=" * 60)
    print("  🤖 Manus AI Clone — الوضع التفاعلي")
    print("=" * 60)
    print("  اكتب 'exit' أو 'quit' للخروج\n")

    from agents.coordinator import MultiAgentCoordinator
    coordinator = MultiAgentCoordinator()

    while True:
        try:
            goal = input("\n🎯 المهمة > ").strip()
            if goal.lower() in ("exit", "quit", "خروج"):
                print("وداعاً! 👋")
                break
            if not goal:
                continue

            print(f"\n⏳ جارٍ تنفيذ: {goal}\n")
            result = coordinator.run(goal, max_iterations=20)

            print("\n" + "=" * 60)
            print(f"✅ النتيجة: {result.get('final_answer', 'اكتمل')}")
            print(f"📊 الإجراءات: {len(result.get('execution_log', []))}")
            if result.get("errors"):
                print(f"⚠️ الأخطاء: {len(result['errors'])}")
                for err in result["errors"][:5]:
                    print(f"  - {err}")
            print("=" * 60)

        except KeyboardInterrupt:
            print("\n\nتم الإيقاف. وداعاً! 👋")
            break
        except Exception as e:
            print(f"❌ خطأ: {e}")


def run_api():
    """تشغيل خادم API"""
    import uvicorn
    from api.server import app

    port = 8000
    logger.info(f"تشغيل API على المنفذ {port}")
    uvicorn.run(app, host="0.0.0.0", port=port)


def run_ui():
    """تشغيل واجهة Streamlit"""
    import subprocess
    logger.info("تشغيل واجهة Streamlit على المنفذ 8501")
    subprocess.run([
        sys.executable, "-m", "streamlit", "run",
        "ui/app.py", "--server.port", "8501",
    ])


def main():
    """نقطة الدخول الرئيسية"""
    parser = argparse.ArgumentParser(
        description="Manus AI Clone — وكيل ذكي مستقل",
    )
    parser.add_argument("goal", nargs="?", help="المهمة المطلوب تنفيذها")
    parser.add_argument("--interactive", "-i", action="store_true", help="الوضع التفاعلي")
    parser.add_argument("--api", action="store_true", help="تشغيل خادم API")
    parser.add_argument("--ui", action="store_true", help="تشغيل واجهة Streamlit")
    parser.add_argument("--max-iterations", type=int, default=20, help="الحد الأقصى للتكرارات")

    args = parser.parse_args()

    if args.api:
        run_api()
    elif args.ui:
        run_ui()
    elif args.interactive:
        run_interactive()
    elif args.goal:
        result = run_task_cli(args.goal, args.max_iterations)
        print(f"\n{'=' * 60}")
        print(f"النتيجة: {result.get('final_answer', 'اكتمل')}")
        print(f"التقدم: {len(result.get('execution_log', []))} إجراء")
        print(f"{'=' * 60}")
    else:
        parser.print_help()
        print("\nأمثلة:")
        print("  python main.py 'ابحث عن أحدث أخبار AI'")
        print("  python main.py --interactive")
        print("  python main.py --api")
        print("  python main.py --ui")


if __name__ == "__main__":
    main()
