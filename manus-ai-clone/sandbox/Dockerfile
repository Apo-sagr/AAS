# ============================================================
# Dockerfile — بيئة المعزولة الكاملة (مثل Manus)
# تحاكي بيئة Manus: Ubuntu 22.04 + Python 3.11 + Node.js 20
# ============================================================

FROM ubuntu:22.04

# تعيين متغيرات البيئة لمنع التفاعل
ENV DEBIAN_FRONTEND=noninteractive
ENV LANG=C.UTF-8
ENV LC_ALL=C.UTF-8

# تثبيت الحزم الأساسية
RUN apt-get update && apt-get install -y \
    curl \
    wget \
    git \
    vim \
    nano \
    build-essential \
    software-properties-common \
    unzip \
    jq \
    bc \
    tree \
    less \
    grep \
    gawk \
    sed \
    poppler-utils \
    wkhtmltopdf \
    antiword \
    unrtf \
    catdoc \
    xmlstarlet \
    csvkit \
    libnss3 \
    libnspr4 \
    libatk1.0-0 \
    libatk-bridge2.0-0 \
    libcups2 \
    libdrm2 \
    libdbus-1-3 \
    libxcb1 \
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
    && rm -rf /var/lib/apt/lists/*

# تثبيت Python 3.11
RUN add-apt-repository ppa:deadsnakes/ppa && \
    apt-get update && \
    apt-get install -y python3.11 python3.11-venv python3.11-dev python3-pip && \
    update-alternatives --install /usr/bin/python3 python3 /usr/bin/python3.11 1 && \
    python3 --version

# تثبيت Node.js 20
RUN curl -fsSL https://deb.nodesource.com/setup_20.x | bash - && \
    apt-get install -y nodejs && \
    node --version && npm --version

# إنشاء مستخدم ubuntu مع صلاحيات sudo
RUN useradd -m -s /bin/bash ubuntu && \
    echo "ubuntu ALL=(ALL) NOPASSWD:ALL" >> /etc/sudoers

# تبديل المستخدم
USER ubuntu
WORKDIR /home/ubuntu

# تثبيت حزم Python الأساسية
RUN pip3 install --user --no-cache-dir \
    requests \
    beautifulsoup4 \
    pandas \
    numpy \
    matplotlib \
    seaborn \
    openpyxl \
    python-dotenv \
    aiofiles \
    httpx

# تثبيت Playwright والمتصفح
RUN pip3 install --user --no-cache-dir playwright && \
    python3 -m playwright install chromium && \
    python3 -m playwright install-deps

# تثبيت duckduckgo-search
RUN pip3 install --user --no-cache-dir duckduckgo-search

# مجلد العمل
RUN mkdir -p /home/ubuntu/workspace /home/ubuntu/output /home/ubuntu/data

# الأدوات الافتراضية المتاحة فوراً
ENV PATH="/home/ubuntu/.local/bin:${PATH}"

# نقطة الدخول
CMD ["/bin/bash"]
