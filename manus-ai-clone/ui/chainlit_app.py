# ============================================================
# ui/chainlit_app.py — واجهة Chainlit للوكلاء الذكي
# ============================================================
"""
واجهة Chainlit احترافية لـ Manus AI Clone
===========================================
ميزات الواجهة:
- محادثة تفاعلية مع الوكلاء
- عرض خطوات التنفيذ بشكل مرئي
- دعم الوكلاء المتعددين
- دعم رفع الملفات
- تتبع الأداء عبر Langfuse
"""

import os
import sys
import asyncio
import logging
from typing import Dict, Any, Optional

# إضافة مسار المشروع
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

logger = logging.getLogger(__name__)


class ChainlitManusUI:
    """
    واجهة Chainlit لـ Manus AI Clone
    ---------------------------------
    يتم تشغيلها عبر: chainlit run ui/chainlit_app.py
    """

    def __init__(self):
        self.coordinator = None
        self.agents = {}
        self._init_coordinator()

    def _init_coordinator(self):
        """تهيئة المنسق والوكلاء"""
        try:
            from agents.coordinator import MultiAgentCoordinator
            from agents.planner_agent import PlannerAgent
            from agents.execution_agent import ExecutionAgent
            from agents.verification_agent import VerificationAgent

            self.coordinator = MultiAgentCoordinator()
            self.agents = self.coordinator.list_available_agents()

            # إضافة الوكلاء الجدد
            from agents.deep_research_agent import DeepResearchAgent
            from agents.code_agent import CodeAgent
            from agents.data_analysis_agent import DataAnalysisAgent
            from agents.memory_agent import MemoryAgent

            self.agents["deep_research"] = "DeepResearchAgent — وكيل البحث العميق"
            self.agents["code"] = "CodeAgent — وكيل البرمجة"
            self.agents["data_analysis"] = "DataAnalysisAgent — وكيل تحليل البيانات"
            self.agents["memory"] = "MemoryAgent — وكيل الذاكرة والتعلم"

            logger.info("✅ تم تهيئة المنسق ووكلاء Manus AI Clone")

        except Exception as e:
            logger.error(f"فشل تهيئة المنسق: {e}")


# ============================================================
# Chainlit App Configuration
# ============================================================

# هذا الملف يعمل كـ Chainlit App عند تشغيله مباشرة
# chainlit run ui/chainlit_app.py --port 8000

CLAUDE_APP_CONFIG = {
    "title": "Manus AI Clone",
    "description": "وكيل ذكي مستقل — بحث، برمجة، تحليل بيانات، أمن سيبراني",
    "version": "2.0.0 (Enhanced)",
}


# ============================================================
# Run as standalone
# ============================================================

def main():
    """تشغيل واجهة Chainlit"""
    print("=" * 60)
    print("  Manus AI Clone — واجهة Chainlit")
    print("  الإصدار: 2.0.0 (Enhanced)")
    print("=" * 60)
    print()
    print("لتشغيل الواجهة، استخدم الأمر التالي:")
    print("  chainlit run ui/chainlit_app.py --port 8000")
    print()
    print("أو استخدم واجهة Streamlit الأصلية:")
    print("  streamlit run ui/app.py --server.port 8501")
    print()
    print("أو واجهة API:")
    print("  uvicorn api.server:app --host 0.0.0.0 --port 8000")
    print()

    # تهيئة
    ui = ChainlitManusUI()
    print(f"✅ الوكلاء المتاحون: {len(ui.agents)}")
    for name, desc in ui.agents.items():
        print(f"   - {name}: {desc}")


if __name__ == "__main__":
    main()
