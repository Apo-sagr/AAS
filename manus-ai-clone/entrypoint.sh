#!/bin/bash
set -e

echo "🚀 بدء تشغيل Manus AI Clone v2.0..."

# تشغيل API في الخلفية
echo "📡 تشغيل واجهة API على المنفذ 8000..."
uvicorn api.server:app --host 0.0.0.0 --port 8000 &
API_PID=$!

# انتظار قصير
sleep 3

# تشغيل Streamlit في الخلفية (إذا كان متاحاً)
if [ -f "ui/streamlit_app.py" ]; then
    echo "🖥️ تشغيل واجهة Streamlit على المنفذ 8501..."
    streamlit run ui/streamlit_app.py --server.port 8501 --server.address 0.0.0.0 &
    UI_PID=$!
elif [ -f "ui/app.py" ]; then
    echo "🖥️ تشغيل واجهة Streamlit على المنفذ 8501..."
    streamlit run ui/app.py --server.port 8501 --server.address 0.0.0.0 &
    UI_PID=$!
elif [ -f "streamlit_app.py" ]; then
    echo "🖥️ تشغيل واجهة Streamlit على المنفذ 8501..."
    streamlit run streamlit_app.py --server.port 8501 --server.address 0.0.0.0 &
    UI_PID=$!
fi

# انتظار أي عملية تنتهي
wait -n $API_PID $UI_PID 2>/dev/null || wait $API_PID
