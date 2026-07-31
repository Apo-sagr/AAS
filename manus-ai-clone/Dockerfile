# ============================================================
# Dockerfile (الجذر) — صورة Docker الموحّدة لـ Manus AI Clone v2.0
# ============================================================
# هذه الصورة تشتّغل كلاً من:
#   - واجهة API (FastAPI على المنفذ 8000)
#   - واجهة المستخدم (Streamlit على المنفذ 8501)
# تُستخدم مع docker-compose.yml عبر `build: .`
# ============================================================

FROM python:3.11-slim

# --- تسمية المشروع ---
LABEL name="manus-ai-clone"
LABEL version="2.0"
LABEL description="Manus AI Clone — نظام وكلاء ذكي متعدد الوكلاء"
LABEL maintainer="Manus AI Clone Team"

WORKDIR /app

# --- تثبيت الحزم النظامية ---
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    curl \
    git \
    wget \
    # مكتبات للعب الصور والوسائط
    libgl1-mesa-glx \
    libglib2.0-0 \
    # مكتبات لـ Playwright
    libnss3 \
    libnspr4 \
    libatk1.0-0 \
    libatk-bridge2.0-0 \
    libcups2 \
    libdrm2 \
    libdbus-1-3 \
    libxkbcommon0 \
    libx11-6 \
    libxcomposite1 \
    libxdamage1 \
    libxext6 \
    libxfixes3 \
    libxrandr2 \
    libgbm1 \
    libpango-1.0-0 \
    libcairo2 \
    libasound2 \
    # أدوات مساعدة
    fonts-liberation \
    fonts-noto-core \
    fonts-noto-cjk \
    && rm -rf /var/lib/apt/lists/*

# --- تثبيت Playwright ---
RUN pip install --no-cache-dir playwright && playwright install --with-deps chromium

# --- نسخ requirements وتثبيتها ---
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# --- نسخ المشروع ---
COPY . .

# --- إنشاء المجلدات اللازمة ---
RUN mkdir -p /app/data /app/data/chroma /app/data/memory /app/data/logs /app/data/uploads

# --- متغيرات البيئة الافتراضية ---
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app \
    DATA_DIR=/app/data \
    LOG_LEVEL=INFO

# --- المنافذ ---
EXPOSE 8000 8501

# --- فحص الصحة ---
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# --- نقطة الدخول ---
# entrypoint.sh يشغّل كلاً من API و Streamlit معاً
RUN chmod +x /app/entrypoint.sh
CMD ["/app/entrypoint.sh"]
