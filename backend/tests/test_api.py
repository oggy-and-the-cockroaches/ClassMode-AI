from __future__ import annotations

import os
from pathlib import Path

import fitz
import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path / "test_classmode.db"
    monkeypatch.setenv("CLASSMODE_DB_PATH", str(db_file))
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)

    from app.main import app

    with TestClient(app) as tc:
        yield tc


def _make_sample_pdf_bytes(text: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    data = doc.tobytes()
    doc.close()
    return data


def test_health_and_capture_flow(client: TestClient):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

    cap_res = client.post(
        "/api/lectures/capture",
        json={
            "mode": "offline",
            "subject": "Operating Systems",
            "transcript": "Aaj deadlock prevention samjhenge. Coffman ke 4 conditions hote hain: mutual exclusion, hold and wait, no preemption, circular wait.",
            "board_ocr": "Deadlock = 4 Coffman Conditions\nPrevention: Break Hold & Wait",
            "language_hint": "Hinglish",
            "confusion_timestamps": ["08:45"],
        },
    )
    assert cap_res.status_code == 200
    data = cap_res.json()
    assert data["subject"] == "Operating Systems"
    assert data["chunks_indexed"] >= 1
    assert len(data["summary"]["key_points"]) >= 1

    conf_res = client.get("/api/confusion")
    assert conf_res.status_code == 200
    marks = conf_res.json()
    assert len(marks) == 1
    assert marks[0]["timestamp_label"] == "08:45"

    resolve_res = client.patch(f"/api/confusion/{marks[0]['id']}/resolve?resolved=true")
    assert resolve_res.status_code == 200
    assert resolve_res.json()["resolved"] is True


def test_overlay_catch_me_up(client: TestClient):
    res = client.post(
        "/api/overlay/catch-me-up",
        json={
            "subject": "DBMS",
            "recent_transcript": "B+ Tree mein saare data pointers leaf level par hote hain aur leaf nodes linked hote hain.",
            "slide_ocr": "B+ Tree Indexing: O(log n) lookup + fast range scans",
            "platform": "YouTube",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert len(body["summary_bullets"]) >= 2
    assert len(body["concept_check"]) == 2


def test_pdf_rag_tutor_and_scheduler(client: TestClient):
    pdf_bytes = _make_sample_pdf_bytes(
        "Virtual Memory Paging divides physical memory into fixed-size frames and logical memory into pages. "
        "A Page Fault occurs when a referenced page is not in RAM and must be loaded from disk."
    )
    up = client.post(
        "/api/rag/upload-pdf",
        data={"subject": "Operating Systems"},
        files={"file": ("os_paging.pdf", pdf_bytes, "application/pdf")},
    )
    assert up.status_code == 200
    assert up.json()["chunks_indexed"] >= 1

    # Mark a confusion on Page Fault
    cm = client.post(
        "/api/confusion",
        json={
            "subject": "Operating Systems",
            "topic": "Page Fault Handling",
            "timestamp_label": "22:10",
            "note": "Need ELI5 explanation",
        },
    )
    assert cm.status_code == 200

    # Generate adaptive schedule
    sched = client.post(
        "/api/schedule/generate",
        json={
            "daily_hours": 3.0,
            "exams": [
                {
                    "subject": "Operating Systems",
                    "exam_date": "2026-12-20",
                    "syllabus_topics": ["CPU Scheduling", "Virtual Memory Paging"],
                }
            ],
        },
    )
    assert sched.status_code == 200
    plan = sched.json()["plan"]["daily_plan"]
    assert len(plan) >= 2
    assert any(item["focus_topic"] == "Page Fault Handling" and item["is_confused_topic"] for item in plan)

    # Ask Grounded Tutor in ELI5 style
    tut = client.post(
        "/api/tutor/ask",
        json={
            "question": "What is a Page Fault?",
            "subject": "Operating Systems",
            "style": "eli5",
            "include_drill": True,
        },
    )
    assert tut.status_code == 200
    tbody = tut.json()
    assert "os_paging.pdf" in tbody["answer"]
    assert len(tbody["citations"]) >= 1
    assert tbody["mcq"] is not None


def test_office_kit_websocket(client: TestClient):
    with client.websocket_connect("/ws/office-kit") as ws:
        client.post(
            "/api/confusion",
            json={
                "subject": "Computer Networks",
                "topic": "TCP Congestion Control",
                "timestamp_label": "11:05",
                "note": "AIMD curve",
            },
        )
        msg = ws.receive_json()
        assert msg["event"] == "confusion_marked"
        assert msg["payload"]["topic"] == "TCP Congestion Control"
