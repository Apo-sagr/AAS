"""
API Server — واجهة API و WebSocket
==================================
FastAPI يوفر:
- POST /api/run — تشغيل مهمة جديدة
- GET /api/status/{session_id} — حالة الجلسة
- WebSocket /ws/{session_id} — بث أحداث في الوقت الفعلي
- GET /api/tools — قائمة الأدوات المتاحة
- GET /api/health — فحص الصحة
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import tempfile
import uuid
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, UploadFile, File, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("api")

app = FastAPI(
    title="Manus Clone API",
    description="واجهة برمجية لوكيل ذكي يشبه Manus AI",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ──────────────────────────────────────────────
# النماذج (Models)
# ──────────────────────────────────────────────

class RunRequest(BaseModel):
    goal: str
    max_iterations: int = 20
    session_id: Optional[str] = None
    use_local_kb: bool = False  # استخدم قاعدة المعرفة المحلية للإجابة

class KBSearchRequest(BaseModel):
    query: str
    k: int = 5


class RunResponse(BaseModel):
    session_id: str
    status: str
    goal: str


class StatusResponse(BaseModel):
    session_id: str
    is_complete: bool
    progress: float
    execution_log: list
    errors: list
    final_answer: str


# ──────────────────────────────────────────────
# الحالة العامة
# ──────────────────────────────────────────────

sessions: Dict[str, Dict[str, Any]] = {}
websocket_clients: Dict[str, list[WebSocket]] = {}


def get_coordinator():
    """الحصول على أو إنشاء المنسق (lazy loading)"""
    from agents.coordinator import MultiAgentCoordinator
    from tools import ALL_TOOLS

    import os
    return MultiAgentCoordinator(
        security_agents_enabled=os.getenv("SECURITY_AGENTS_ENABLED", "true").lower() == "true",
    )


async def broadcast_event(session_id: str, event: Dict[str, Any]) -> None:
    """بث حدث لجميع عملاء WebSocket للجلسة"""
    if session_id in websocket_clients:
        message = json.dumps(event, ensure_ascii=False)
        for ws in websocket_clients[session_id]:
            try:
                await ws.send_text(message)
            except Exception:
                pass


# ──────────────────────────────────────────────
# المسارات (Routes)
# ──────────────────────────────────────────────

@app.get("/api/health")
async def health():
    """فحص الصحة"""
    return {"status": "healthy", "service": "manus-clone-api", "version": "1.0.0"}


@app.get("/api/tools")
async def list_tools():
    """قائمة الأدوات المتاحة"""
    try:
        from tools import ALL_TOOLS, TOOL_COUNT
        tools_info = []
        for tool in ALL_TOOLS:
            info = {
                "name": getattr(tool, "name", "unknown"),
                "description": getattr(tool, "description", "")[:200],
            }
            tools_info.append(info)
        return {"count": TOOL_COUNT, "tools": tools_info}
    except Exception as e:
        return {"error": str(e), "count": 0, "tools": []}


@app.post("/api/run", response_model=RunResponse)
async def run_task(request: RunRequest):
    """تشغيل مهمة جديدة"""
    session_id = request.session_id or str(uuid.uuid4())
    sessions[session_id] = {
        "goal": request.goal,
        "status": "running",
        "is_complete": False,
        "progress": 0.0,
        "execution_log": [],
        "errors": [],
        "final_answer": "",
    }

    # تشغيل المهمة في الخلفية
    asyncio.create_task(
        _run_task_background(session_id, request.goal, request.max_iterations)
    )

    return RunResponse(
        session_id=session_id,
        status="started",
        goal=request.goal,
    )


async def _run_task_background(session_id: str, goal: str, max_iterations: int):
    """تشغيل المهمة في الخلفية"""
    try:
        await broadcast_event(session_id, {"type": "start", "goal": goal})

        coordinator = get_coordinator()
        result = await asyncio.get_event_loop().run_in_executor(
            None, coordinator.run, goal, max_iterations
        )

        sessions[session_id].update({
            "status": "complete",
            "is_complete": result.get("is_complete", True),
            "progress": 100.0,
            "execution_log": result.get("execution_log", []),
            "errors": result.get("errors", []),
            "final_answer": result.get("final_answer", ""),
        })

        await broadcast_event(session_id, {
            "type": "complete",
            "result": sessions[session_id],
        })

    except Exception as e:
        logger.error(f"Task error: {e}")
        sessions[session_id]["status"] = "error"
        sessions[session_id]["errors"].append(str(e))
        await broadcast_event(session_id, {"type": "error", "error": str(e)})


@app.get("/api/status/{session_id}", response_model=StatusResponse)
async def get_status(session_id: str):
    """حالة الجلسة"""
    session = sessions.get(session_id)
    if not session:
        return StatusResponse(
            session_id=session_id,
            is_complete=False,
            progress=0.0,
            execution_log=[],
            errors=["الجلسة غير موجودة"],
            final_answer="",
        )
    return StatusResponse(
        session_id=session_id,
        is_complete=session["is_complete"],
        progress=session["progress"],
        execution_log=session["execution_log"],
        errors=session["errors"],
        final_answer=session["final_answer"],
    )


@app.get("/api/sessions")
async def list_sessions():
    """قائمة الجلسات"""
    return {
        "sessions": [
            {"session_id": sid, "goal": s["goal"], "status": s["status"]}
            for sid, s in sessions.items()
        ]
    }


@app.delete("/api/sessions/{session_id}")
async def delete_session(session_id: str):
    """حذف جلسة"""
    if session_id in sessions:
        del sessions[session_id]
    return {"deleted": session_id}


# ──────────────────────────────────────────────
# قاعدة المعرفة المحلية (Knowledge Base)
# ──────────────────────────────────────────────

SUPPORTED_KB_EXTENSIONS = [".pdf", ".docx", ".txt", ".md", ".csv"]


@app.post("/api/ingest")
async def ingest_files(files: List[UploadFile] = File(...)):
    """
    رفع ملفات إلى قاعدة المعرفة المحلية.

    تتناقل الملفات المرفوعة إلى مجلد مؤقت، ثم تتم قراءتها وتحويلها
    إلى متجهات (Embeddings) وتخزينها في ChromaDB.

    الأنواع المدعومة: PDF, DOCX, TXT, MD, CSV
    """
    try:
        from modules.user_knowledge import UserKnowledgeBase

        if not files:
            return {"success": False, "error": "لم يتم رفع أي ملفات"}

        # حفظ الملفات المرفوعة في مجلد مؤقت
        tmp_dir = os.path.join(tempfile.gettempdir(), "manus_kb_ingest")
        os.makedirs(tmp_dir, exist_ok=True)

        saved_paths = []
        skipped = []

        for f in files:
            ext = os.path.splitext(f.filename)[1].lower()
            if ext not in SUPPORTED_KB_EXTENSIONS:
                skipped.append(f"{f.filename} (نوع غير مدعوم)")
                continue

            save_path = os.path.join(tmp_dir, f.filename)
            with open(save_path, "wb") as out:
                out.write(await f.read())
            saved_paths.append(save_path)

        if not saved_paths:
            return {"success": False, "error": "لا توجد ملفات مدعومة", "skipped": skipped}

        result = UserKnowledgeBase.ingest_files(saved_paths)

        # تنظيف الملفات المؤقتة
        for p in saved_paths:
            try:
                os.remove(p)
            except OSError:
                pass

        return {
            "success": result.get("success", 0),
            "failed": result.get("failed", 0),
            "total_chunks": result.get("total_chunks", 0),
            "embedding_provider": result.get("embedding_provider", ""),
            "errors": result.get("errors", []),
            "skipped": skipped,
        }

    except Exception as e:
        logger.error(f"Ingest error: {e}")
        return {"success": False, "error": str(e)}


@app.post("/api/kb/search")
async def kb_search(request: KBSearchRequest):
    """
    البحث الدلالي (Semantic Search) في قاعدة المعرفة المحلية.
    """
    try:
        from modules.user_knowledge import UserKnowledgeBase

        results = UserKnowledgeBase.search(request.query, k=request.k)
        return {
            "query": request.query,
            "k": request.k,
            "results": results,
            "count": len(results),
        }
    except Exception as e:
        return {"error": str(e), "results": [], "count": 0}


@app.get("/api/kb/files")
async def kb_list_files():
    """
    قائمة الملفات المخزنة في قاعدة المعرفة.
    """
    try:
        from modules.user_knowledge import UserKnowledgeBase
        return UserKnowledgeBase.list_files()
    except Exception as e:
        return {"files": [], "total_files": 0, "total_chunks": 0, "error": str(e)}


@app.get("/api/kb/stats")
async def kb_stats():
    """
    إحصائيات قاعدة المعرفة المحلية.
    """
    try:
        from modules.user_knowledge import UserKnowledgeBase
        return UserKnowledgeBase.get_stats()
    except Exception as e:
        return {"total_files": 0, "total_chunks": 0, "error": str(e)}


@app.delete("/api/kb/clear")
async def kb_clear():
    """
    مسح قاعدة المعرفة المحلية بالكامل.
    """
    try:
        from modules.user_knowledge import UserKnowledgeBase
        return UserKnowledgeBase.clear()
    except Exception as e:
        return {"success": False, "error": str(e)}


# ──────────────────────────────────────────────
# WebSocket
# ──────────────────────────────────────────────

@app.websocket("/ws/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str):
    """بث أحداث الجلسة في الوقت الفعلي"""
    await websocket.accept()

    if session_id not in websocket_clients:
        websocket_clients[session_id] = []
    websocket_clients[session_id].append(websocket)

    try:
        # إرسال الحالة الحالية
        session = sessions.get(session_id)
        if session:
            await websocket.send_text(json.dumps({
                "type": "status",
                "session": session,
            }, ensure_ascii=False))

        # انتظار رسائل من العميل
        while True:
            data = await websocket.receive_text()
            # يمكن معالجة أوامر من العميل هنا
            await websocket.send_text(json.dumps({
                "type": "ack",
                "message": "تم الاستلام",
            }, ensure_ascii=False))

    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected: {session_id}")
    finally:
        if session_id in websocket_clients:
            websocket_clients[session_id].remove(websocket)
            if not websocket_clients[session_id]:
                del websocket_clients[session_id]


# ──────────────────────────────────────────────
# نقطة الدخول
# ──────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=int(__import__("os").getenv("API_PORT", 8000)),
    )
