from __future__ import annotations

import json
import os
from contextlib import asynccontextmanager
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from . import agents, db, rag
from .models import (
    CatchMeUpRequest,
    ConfusionMarkRequest,
    ExamDateItem,
    LectureCaptureRequest,
    ScheduleRequest,
    TutorRequest,
)

load_dotenv()


class OfficeKitHub:
    """Manages WebSocket connections for iQOO Office Kit laptop sync."""

    def __init__(self) -> None:
        self.connections: list[WebSocket] = []

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        self.connections.append(ws)

    def disconnect(self, ws: WebSocket) -> None:
        if ws in self.connections:
            self.connections.remove(ws)

    async def broadcast(self, event_type: str, payload: dict[str, Any]) -> None:
        message = json.dumps({"event": event_type, "payload": payload})
        stale: list[WebSocket] = []
        for ws in self.connections:
            try:
                await ws.send_text(message)
            except Exception:
                stale.append(ws)
        for ws in stale:
            self.disconnect(ws)


hub = OfficeKitHub()


@asynccontextmanager
async def lifespan(_: FastAPI):
    db.init_db()
    yield


app = FastAPI(
    title="ClassMode AI Backend",
    description="OS-Level Classroom & Exam Co-Pilot API + Syllabus RAG + iQOO Office Kit Sync",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
async def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "service": "ClassMode AI",
        "openrouter_configured": bool(os.getenv("OPENROUTER_API_KEY", "").strip()),
        "lectures_count": len(db.list_lectures(limit=100)),
        "open_confusions": len(db.list_confusion_marks(include_resolved=False)),
        "rag_chunks": len(db.list_rag_documents()),
    }


@app.post("/api/lectures/capture")
async def capture_lecture(req: LectureCaptureRequest) -> dict[str, Any]:
    summary = await agents.run_capture_summarizer_agent(req)
    title = summary.get("title", f"{req.subject} Lecture")
    lecture_id = db.insert_lecture(
        mode=req.mode,
        subject=req.subject,
        title=title,
        raw_transcript=req.transcript,
        board_ocr=req.board_ocr,
        summary=summary,
    )
    combined_for_rag = (
        f"Title: {title}\n"
        f"Key Points: {' '.join(summary.get('key_points', []))}\n"
        f"Board: {req.board_ocr}\n"
        f"Transcript: {req.transcript}"
    )
    chunks_indexed = rag.index_lecture_notes(req.subject, title, combined_for_rag)

    for ts in req.confusion_timestamps:
        db.insert_confusion_mark(
            lecture_id=lecture_id,
            subject=req.subject,
            topic=title,
            timestamp_label=ts,
            note="Marked via ClassMode OS trigger",
        )

    result = {
        "id": lecture_id,
        "mode": req.mode,
        "subject": req.subject,
        "title": title,
        "summary": summary,
        "chunks_indexed": chunks_indexed,
    }
    await hub.broadcast("lecture_captured", result)
    return result


@app.get("/api/lectures")
async def get_lectures() -> list[dict[str, Any]]:
    return db.list_lectures()


@app.post("/api/confusion")
async def mark_confusion(req: ConfusionMarkRequest) -> dict[str, Any]:
    mark_id = db.insert_confusion_mark(
        lecture_id=req.lecture_id,
        subject=req.subject,
        topic=req.topic,
        timestamp_label=req.timestamp_label,
        note=req.note,
    )
    payload = {
        "id": mark_id,
        "lecture_id": req.lecture_id,
        "subject": req.subject,
        "topic": req.topic,
        "timestamp_label": req.timestamp_label,
        "note": req.note,
        "resolved": 0,
    }
    await hub.broadcast("confusion_marked", payload)
    return payload


@app.get("/api/confusion")
async def get_confusions(include_resolved: bool = True) -> list[dict[str, Any]]:
    return db.list_confusion_marks(include_resolved=include_resolved)


@app.patch("/api/confusion/{mark_id}/resolve")
async def resolve_confusion(mark_id: int, resolved: bool = True) -> dict[str, Any]:
    ok = db.toggle_confusion_resolved(mark_id, resolved)
    if not ok:
        raise HTTPException(status_code=404, detail="Confusion mark not found")
    payload = {"id": mark_id, "resolved": resolved}
    await hub.broadcast("confusion_updated", payload)
    return payload


@app.post("/api/overlay/catch-me-up")
async def catch_me_up(req: CatchMeUpRequest) -> dict[str, Any]:
    res = await agents.run_catch_me_up_agent(req)
    await hub.broadcast("catch_me_up", {"subject": req.subject, "platform": req.platform, **res})
    return res


@app.post("/api/rag/upload-pdf")
async def upload_pdf(
    subject: str = Form(...),
    file: UploadFile = File(...),
) -> dict[str, Any]:
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Please upload a valid .pdf file")
    pdf_bytes = await file.read()
    if not pdf_bytes:
        raise HTTPException(status_code=400, detail="Uploaded PDF is empty")
    info = rag.index_pdf(pdf_bytes, filename=file.filename, subject=subject)
    await hub.broadcast("pdf_indexed", info)
    return info


@app.get("/api/rag/documents")
async def get_rag_documents(subject: str | None = None) -> list[dict[str, Any]]:
    return db.list_rag_documents(subject=subject)


@app.post("/api/schedule/generate")
async def generate_schedule(req: ScheduleRequest) -> dict[str, Any]:
    plan = await agents.run_exam_scheduler_agent(req)
    schedule_id = db.save_schedule(plan)
    result = {"id": schedule_id, "plan": plan}
    await hub.broadcast("schedule_updated", result)
    return result


@app.get("/api/schedule/latest")
async def latest_schedule() -> dict[str, Any]:
    latest = db.get_latest_schedule()
    return latest or {"id": None, "plan": {"strategy_summary": "No schedule generated yet.", "daily_plan": []}}


@app.post("/api/tutor/ask")
async def ask_tutor(req: TutorRequest) -> dict[str, Any]:
    return await agents.run_tutor_agent(req)


@app.post("/api/demo/seed")
async def seed_demo_data() -> dict[str, Any]:
    """Seeds realistic Indian college lecture + confusion + schedule data for instant demo."""
    existing = db.list_lectures(limit=5)
    if existing:
        return {"seeded": False, "message": "Demo data already exists", "lectures": len(existing)}

    cap = await capture_lecture(
        LectureCaptureRequest(
            mode="offline",
            subject="DBMS",
            transcript=(
                "Aaj hum B+ Tree indexing aur Normalization (BCNF) samjhenge. "
                "B+ Tree mein saare actual data pointers leaf nodes par hote hain aur leaf nodes linked list banate hain, "
                "isliye range queries bahut fast hoti hain. BCNF mein har determinant ek candidate key hona chahiye."
            ),
            board_ocr="B+ Tree: Internal nodes = Keys only | Leaf nodes = Keys + Data Pointers (Linked)\nBCNF: For X -> Y, X must be Super Key",
            language_hint="Hinglish",
            confusion_timestamps=["14:20"],
        )
    )
    sched = await generate_schedule(
        ScheduleRequest(
            daily_hours=3.5,
            exams=[
                ExamDateItem(
                    subject="DBMS",
                    exam_date="2026-12-18",
                    syllabus_topics=["B+ Tree Indexing", "BCNF Normalization", "ACID & Concurrency"],
                ),
                ExamDateItem(
                    subject="Operating Systems",
                    exam_date="2026-12-21",
                    syllabus_topics=["Deadlock Prevention", "Virtual Memory Paging"],
                ),
            ],
        )
    )
    return {"seeded": True, "lecture_id": cap["id"], "schedule_id": sched["id"]}


@app.websocket("/ws/office-kit")
async def office_kit_ws(ws: WebSocket) -> None:
    await hub.connect(ws)
    try:
        while True:
            _ = await ws.receive_text()
    except WebSocketDisconnect:
        hub.disconnect(ws)
