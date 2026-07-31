"""
Streamlit UI — واجهة المستخدم
==============================
واجهة تفاعلية لوكيل Manus AI clone:
- إدخال المهمة
- عرض التقدم في الوقت الفعلي
- عرض سجل التنفيذ
- عرض الأخطاء والنتائج
- قاعدة المعرفة المحلية: رفع ملفات، بحث، دردشة
"""

import json
import requests
import streamlit as st

# ──────────────────────────────────────────────────────────────────
# إعداد الصفحة
# ──────────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="Manus AI Clone",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

API_URL = "http://localhost:8000"

# ──────────────────────────────────────────────────────────────────
# الشريط الجانبي
# ──────────────────────────────────────────────────────────────────

with st.sidebar:
    st.title("🤖 Manus AI Clone")
    st.markdown("---")
    st.markdown("### الإعدادات")
    max_iterations = st.slider("الحد الأقصى للتكرارات", 5, 50, 20)

    # خيار قاعدة المعرفة المحلية
    use_local_kb = st.checkbox(
        "📚 استخدام قاعدة المعرفة المحلية",
        value=False,
        help="عند التفعيل، سيبحث الوكيل في ملفاتك المحلية قبل البحث في الإنترنت",
    )
    st.session_state["use_local_kb"] = use_local_kb

    st.markdown("---")

    st.markdown("### الأدوات المتاحة")
    try:
        resp = requests.get(f"{API_URL}/api/tools", timeout=5)
        if resp.status_code == 200:
            data = resp.json()
            st.metric("عدد الأدوات", data.get("count", 0))
            with st.expander("تفاصيل الأدوات"):
                for tool in data.get("tools", []):
                    st.markdown(f"**{tool['name']}**: {tool['description'][:100]}")
    except Exception:
        st.warning("تعذر الاتصال بالخادم")

    st.markdown("---")
    st.markdown("### الجلسات السابقة")
    try:
        resp = requests.get(f"{API_URL}/api/sessions", timeout=5)
        if resp.status_code == 200:
            sessions = resp.json().get("sessions", [])
            for s in sessions[:10]:
                st.markdown(f"- `{s['session_id'][:8]}...` {s['status']}")
    except Exception:
        pass

# ──────────────────────────────────────────────────────────────────
# التبويبات الرئيسية
# ──────────────────────────────────────────────────────────────────

tab_task, tab_kb, tab_chat = st.tabs([
    "🎯 المهمة",
    "📚 قاعدة المعرفة المحلية",
    "💬 الدردشة مع قاعدة المعرفة",
])

# ──────────────────────────────────────────────────────────────────
# تبويب 1: المهمة
# ──────────────────────────────────────────────────────────────────

with tab_task:
    st.title("🎯 وكيل Manus AI Clone")

    if use_local_kb:
        st.info("📚 وضع قاعدة المعرفة المحلية مفعّل — سيبحث الوكيل في ملفاتك أولاً")

    st.markdown("أدخل المهمة التي تريد من الوكيل تنفيذها:")

    goal = st.text_area(
        "المهمة",
        value="",
        height=100,
        placeholder="مثال: ابحث عن أحدث أخبار الذكاء الاصطناعي واكتب تقريراً عنها",
        key="task_goal",
    )

    col1, col2 = st.columns([3, 1])

    with col1:
        if st.button("🚀 تشغيل المهمة", type="primary", disabled=not goal):
            with st.spinner("جارٍ تشغيل المهمة..."):
                try:
                    payload = {
                        "goal": goal,
                        "max_iterations": max_iterations,
                        "use_local_kb": use_local_kb,
                    }
                    resp = requests.post(
                        f"{API_URL}/api/run",
                        json=payload,
                        timeout=10,
                    )
                    if resp.status_code == 200:
                        data = resp.json()
                        st.session_state["current_session"] = data["session_id"]
                        st.success(f"تم بدء المهمة! رقم الجلسة: `{data['session_id']}`")
                        st.rerun()
                    else:
                        st.error(f"خطأ: {resp.text}")
                except Exception as e:
                    st.error(f"تعذر الاتصال بالخادم: {e}")

    with col2:
        if st.button("🔄 تحديث"):
            st.rerun()

    # عرض حالة الجلسة
    session_id = st.session_state.get("current_session")

    if session_id:
        st.markdown("---")
        st.markdown(f"### 📊 حالة الجلسة: `{session_id}`")

        try:
            resp = requests.get(f"{API_URL}/api/status/{session_id}", timeout=5)
            if resp.status_code == 200:
                data = resp.json()

                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("الحالة", "مكتمل ✅" if data["is_complete"] else "قيد التنفيذ 🔄")
                with col2:
                    st.metric("التقدم", f"{data['progress']}%")
                with col3:
                    st.metric("عدد الأخطاء", len(data["errors"]))

                st.progress(data["progress"] / 100)

                if data["final_answer"]:
                    st.markdown("### 📝 النتيجة النهائية")
                    st.info(data["final_answer"])

                if data["execution_log"]:
                    st.markdown("### 📋 سجل التنفيذ")
                    for i, log in enumerate(data["execution_log"], 1):
                        with st.expander(f"{i}. {log.get('tool', 'unknown')} — {'✅' if log.get('success') else '❌'}"):
                            st.markdown(f"**الخطوة:** {log.get('step', '')}")
                            st.code(log.get("result", ""), language="text")

                if data["errors"]:
                    st.markdown("### ⚠️ الأخطاء")
                    for error in data["errors"]:
                        st.error(error)

        except Exception as e:
            st.error(f"تعذر الحصول على الحالة: {e}")

# ──────────────────────────────────────────────────────────────────
# تبويب 2: قاعدة المعرفة المحلية
# ──────────────────────────────────────────────────────────────────

with tab_kb:
    st.title("📚 قاعدة المعرفة المحلية الذكية")
    st.markdown("""
    ارفع ملفاتك (PDF, DOCX, TXT, MD, CSV) وسيتم تحويلها تلقائياً إلى
    قاعدة بيانات ذكية (Vector Database) باستخدام Embeddings و ChromaDB.
    يمكنك بعدها البحث فيها والدردشة معها.
    """)

    # --- رفع الملفات ---
    st.markdown("### 📤 رفع الملفات")
    uploaded_files = st.file_uploader(
        "اختر الملفات",
        type=["pdf", "docx", "txt", "md", "csv"],
        accept_multiple_files=True,
        help="الأنواع المدعومة: PDF, DOCX, TXT, MD, CSV",
    )

    col_upload, col_clear = st.columns([3, 1])

    with col_upload:
        if uploaded_files and st.button("📥 استقبال الملفات", type="primary"):
            with st.spinner("جارٍ قراءة الملفات وتحويلها إلى متجهات..."):
                try:
                    # إرسال الملفات إلى API
                    files_to_send = []
                    for uf in uploaded_files:
                        files_to_send.append(("files", (uf.name, uf.getvalue(), "application/octet-stream")))

                    resp = requests.post(
                        f"{API_URL}/api/ingest",
                        files=files_to_send,
                        timeout=120,
                    )

                    if resp.status_code == 200:
                        result = resp.json()
                        if result.get("success", 0) > 0:
                            st.success(
                                f"✅ تم استقبال {result['success']} ملف بنجاح! "
                                f"إجمالي الأجزاء: {result.get('total_chunks', 0)}"
                            )
                            st.info(f"🧠 نوع الـ Embedding: {result.get('embedding_provider', '')}")
                            if result.get("skipped"):
                                st.warning("الملفات المتخطاة: " + ", ".join(result["skipped"]))
                            if result.get("failed", 0) > 0:
                                st.warning(f"⚠️ فشل {result['failed']} ملف")
                                for err in result.get("errors", []):
                                    st.error(err)
                        else:
                            st.error("❌ فشل استقبال جميع الملفات")
                            for err in result.get("errors", []):
                                st.error(err)
                    else:
                        st.error(f"خطأ في الاستقبال: {resp.text}")
                except Exception as e:
                    st.error(f"تعذر الاتصال بالخادم: {e}")

    with col_clear:
        if st.button("🗑️ مسح القاعدة"):
            try:
                resp = requests.delete(f"{API_URL}/api/kb/clear", timeout=10)
                if resp.status_code == 200:
                    st.success("✅ تم مسح قاعدة المعرفة")
                    st.rerun()
                else:
                    st.error(f"خطأ: {resp.text}")
            except Exception as e:
                st.error(f"تعذر الاتصال: {e}")

    st.markdown("---")

    # --- إحصائيات ---
    st.markdown("### 📊 الإحصائيات")
    try:
        resp = requests.get(f"{API_URL}/api/kb/stats", timeout=5)
        if resp.status_code == 200:
            stats = resp.json()
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("إجمالي الملفات", stats.get("total_files", 0))
            with col2:
                st.metric("إجمالي الأجزاء", stats.get("total_chunks", 0))
            with col3:
                st.metric("نوع الـ Embedding", stats.get("embedding_provider", "غير معروف"))
    except Exception:
        st.warning("تعذر الحصول على الإحصائيات")

    st.markdown("---")

    # --- قائمة الملفات ---
    st.markdown("### 📁 الملفات المخزنة")
    try:
        resp = requests.get(f"{API_URL}/api/kb/files", timeout=5)
        if resp.status_code == 200:
            info = resp.json()
            if info.get("total_files", 0) > 0:
                for f in info.get("files", []):
                    st.markdown(
                        f"- **{f['file']}** ({f.get('file_type', '?')}) — {f.get('chunks', 0)} جزء"
                    )
            else:
                st.info("📭 قاعدة المعرفة فارغة. ارفع ملفات لبدء الاستخدام.")
    except Exception:
        st.warning("تعذر الحصول على قائمة الملفات")

# ──────────────────────────────────────────────────────────────────
# تبويب 3: الدردشة مع قاعدة المعرفة
# ──────────────────────────────────────────────────────────────────

with tab_chat:
    st.title("💬 الدردشة مع قاعدة المعرفة المحلية")
    st.markdown("""
    اسأل أي سؤال وسيقوم النظام بالبحث في ملفاتك المحلية والإجابة بناءً عليها.
    """)

    # تهيئة سجل الدردشة
    if "kb_chat_messages" not in st.session_state:
        st.session_state["kb_chat_messages"] = []

    # عرض الرسائل السابقة
    for msg in st.session_state["kb_chat_messages"]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("sources"):
                with st.expander("📚 المصادر"):
                    for src in msg["sources"]:
                        st.markdown(
                            f"- **{src.get('file', '?')}** (صفحة {src.get('page', '?')}) "
                            f"— نسبة التطابق: {src.get('score', 0):.2%}"
                        )
                        st.text(src.get("text", "")[:300] + "..." if len(src.get("text", "")) > 300 else src.get("text", ""))

    # حقل الإدخال
    if prompt := st.chat_input("اسأل عن أي شيء في ملفاتك..."):
        # عرض سؤال المستخدم
        st.session_state["kb_chat_messages"].append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        # البحث في قاعدة المعرفة
        with st.chat_message("assistant"):
            with st.spinner("🔍 جارٍ البحث في قاعدة المعرفة..."):
                try:
                    resp = requests.post(
                        f"{API_URL}/api/kb/search",
                        json={"query": prompt, "k": 5},
                        timeout=30,
                    )

                    if resp.status_code == 200:
                        data = resp.json()
                        results = data.get("results", [])

                        if not results:
                            answer = "لم أجد أي معلومات في قاعدة المعرفة المحلية. تأكد من رفع ملفاتك في تبويب 'قاعدة المعرفة المحلية'."
                            st.markdown(answer)
                            st.session_state["kb_chat_messages"].append({
                                "role": "assistant",
                                "content": answer,
                                "sources": [],
                            })
                        else:
                            # بناء إجابة من النتائج
                            answer_parts = [
                                "🔍 **نتائج البحث في قاعدة المعرفة المحلية:**",
                                "",
                            ]

                            for i, r in enumerate(results, 1):
                                text = r.get("text", "")
                                file_name = r.get("file", "غير معروف")
                                page = r.get("page_number", "?")
                                score = r.get("score", 0)

                                answer_parts.append(
                                    f"**النتيجة {i}** (من `{file_name}`، صفحة {page}، تطابق {score:.2%}):"
                                )
                                answer_parts.append(text)
                                answer_parts.append("")

                            answer = "\n".join(answer_parts)
                            st.markdown(answer)

                            # عرض المصادر
                            sources = []
                            with st.expander("📚 المصادر"):
                                for r in results:
                                    sources.append(r)
                                    st.markdown(
                                        f"- **{r.get('file', '?')}** (صفحة {r.get('page', '?')}) "
                                        f"— نسبة التطابق: {r.get('score', 0):.2%}"
                                    )
                                    full_text = r.get("text", "")
                                    st.text(full_text[:500] + "..." if len(full_text) > 500 else full_text)

                            st.session_state["kb_chat_messages"].append({
                                "role": "assistant",
                                "content": answer,
                                "sources": sources,
                            })
                    else:
                        st.error(f"خطأ في البحث: {resp.text}")

                except Exception as e:
                    st.error(f"تعذر الاتصال بالخادم: {e}")

    # زر مسح الدردشة
    if st.session_state["kb_chat_messages"]:
        if st.button("🧹 مسح الدردشة"):
            st.session_state["kb_chat_messages"] = []
            st.rerun()

# ──────────────────────────────────────────────────────────────────
# تذييل
# ──────────────────────────────────────────────────────────────────

st.markdown("---")
st.markdown("""
<div style='text-align: center; color: gray;'>
    Manus AI Clone — مبني بـ LangGraph + CodeAct + Playwright + RAG
</div>
""", unsafe_allow_html=True)
