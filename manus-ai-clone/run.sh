#!/bin/bash
# ───────────────────────────────────────────────────────────
#  Manus AI Clone — سكربت التشغيل الرئيسي
#  الاستخدام:
#    ./run.sh setup    — إعداد البيئة وتثبيت التبعيات
#    ./run.sh api      — تشغيل خادم API
#    ./run.sh ui       — تشغيل واجهة Streamlit
#    ./run.sh docker   — تشغيل عبر Docker
#    ./run.sh test     — تشغيل الاختبارات
#    ./run.sh task     — تشغيل مهمة من سطر الأوامر
# ───────────────────────────────────────────────────────────

set -e

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$PROJECT_DIR"

# الألوان
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}🤖 Manus AI Clone${NC}"

# ───────────────────────────────────────────────────────────

setup() {
    echo -e "${YELLOW}📦 إعداد البيئة...${NC}"

    # إنشاء بيئة افتراضية
    if [ ! -d "venv" ]; then
        python3 -m venv venv
        echo -e "${GREEN}✅ تم إنشاء البيئة الافتراضية${NC}"
    fi

    # تفعيل البيئة
    source venv/bin/activate

    # ترقية pip
    pip install --upgrade pip

    # تثبيت التبعيات
    if [ -f "requirements.txt" ]; then
        pip install -r requirements.txt
        echo -e "${GREEN}✅ تم تثبيت التبعيات${NC}"
    fi

    # تثبيت متصفح Playwright
    python -m playwright install chromium
    echo -e "${GREEN}✅ تم تثبيت Chromium${NC}"

    # إنشاء المجلدات
    mkdir -p data logs output tmp

    # نسخ ملف .env
    if [ ! -f ".env" ]; then
        cp .env.example .env
        echo -e "${YELLOW}⚠️  تم إنشاء ملف .env — عدّله بإضافة مفاتيح API${NC}"
    fi

    echo -e "${GREEN}✅ اكتمل الإعداد!${NC}"
}

run_api() {
    echo -e "${YELLOW}🚀 تشغيل خادم API على المنفذ 8000...${NC}"
    if [ -d "venv" ]; then source venv/bin/activate; fi
    python main.py --api
}

run_ui() {
    echo -e "${YELLOW}🖥️  تشغيل واجهة Streamlit على المنفذ 8501...${NC}"
    if [ -d "venv" ]; then source venv/bin/activate; fi
    python main.py --ui
}

run_docker() {
    echo -e "${YELLOW}🐳 تشغيل عبر Docker Compose...${NC}"
    docker-compose up --build
}

run_tests() {
    echo -e "${YELLOW}🧪 تشغيل الاختبارات...${NC}"
    if [ -d "venv" ]; then source venv/bin/activate; fi
    python -m pytest tests/ -v
}

run_task() {
    if [ -d "venv" ]; then source venv/bin/activate; fi
    python main.py "$@"
}

# ───────────────────────────────────────────────────────────

case "$1" in
    setup)
        setup
        ;;
    api)
        run_api
        ;;
    ui)
        run_ui
        ;;
    docker)
        run_docker
        ;;
    test)
        run_tests
        ;;
    task)
        shift
        run_task "$@"
        ;;
    *)
        echo "الاستخدام: $0 {setup|api|ui|docker|test|task \"المهمة\"}"
        echo ""
        echo "الأوامر:"
        echo "  setup   — إعداد البيئة وتثبيت التبعيات"
        echo "  api     — تشغيل خادم API (منفذ 8000)"
        echo "  ui      — تشغيل واجهة Streamlit (منفذ 8501)"
        echo "  docker  — تشغيل عبر Docker Compose"
        echo "  test    — تشغيل الاختبارات"
        echo "  task    — تشغيل مهمة من سطر الأوامر"
        exit 1
        ;;
esac
