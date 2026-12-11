from __future__ import annotations

import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "data" / "classmode.db"


def get_db_path() -> Path:
    env_path = os.getenv("CLASSMODE_DB_PATH")
    return Path(env_path) if env_path else DEFAULT_DB_PATH


@contextmanager
def get_conn() -> Iterator[sqlite3.Connection]:
    db_path = get_db_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS lectures (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                mode TEXT NOT NULL,
                subject TEXT NOT NULL,
                title TEXT NOT NULL,
                raw_transcript TEXT NOT NULL,
                board_ocr TEXT NOT NULL,
                summary_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS confusion_marks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                lecture_id INTEGER,
                subject TEXT NOT NULL,
                topic TEXT NOT NULL,
                timestamp_label TEXT NOT NULL,
                note TEXT NOT NULL,
                resolved INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS rag_documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_type TEXT NOT NULL,
                source_name TEXT NOT NULL,
                subject TEXT NOT NULL,
                chunk_index INTEGER NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS schedules (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                plan_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            """
        )


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def insert_lecture(
    mode: str,
    subject: str,
    title: str,
    raw_transcript: str,
    board_ocr: str,
    summary: dict[str, Any],
) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO lectures (mode, subject, title, raw_transcript, board_ocr, summary_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (mode, subject, title, raw_transcript, board_ocr, json.dumps(summary), _now()),
        )
        return int(cur.lastrowid)


def list_lectures(limit: int = 30) -> list[dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM lectures ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    out: list[dict[str, Any]] = []
    for r in rows:
        item = dict(r)
        item["summary"] = json.loads(item.pop("summary_json"))
        out.append(item)
    return out


def insert_confusion_mark(
    lecture_id: int | None,
    subject: str,
    topic: str,
    timestamp_label: str,
    note: str,
) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO confusion_marks (lecture_id, subject, topic, timestamp_label, note, resolved, created_at)
            VALUES (?, ?, ?, ?, ?, 0, ?)
            """,
            (lecture_id, subject, topic, timestamp_label, note, _now()),
        )
        return int(cur.lastrowid)


def list_confusion_marks(include_resolved: bool = True) -> list[dict[str, Any]]:
    with get_conn() as conn:
        if include_resolved:
            rows = conn.execute("SELECT * FROM confusion_marks ORDER BY id DESC").fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM confusion_marks WHERE resolved = 0 ORDER BY id DESC"
            ).fetchall()
    return [dict(r) for r in rows]


def toggle_confusion_resolved(mark_id: int, resolved: bool) -> bool:
    with get_conn() as conn:
        cur = conn.execute(
            "UPDATE confusion_marks SET resolved = ? WHERE id = ?",
            (1 if resolved else 0, mark_id),
        )
        return cur.rowcount > 0


def insert_rag_chunks(
    source_type: str,
    source_name: str,
    subject: str,
    chunks: list[str],
) -> int:
    now = _now()
    with get_conn() as conn:
        for idx, chunk in enumerate(chunks):
            conn.execute(
                """
                INSERT INTO rag_documents (source_type, source_name, subject, chunk_index, content, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (source_type, source_name, subject, idx, chunk, now),
            )
    return len(chunks)


def list_rag_documents(subject: str | None = None) -> list[dict[str, Any]]:
    with get_conn() as conn:
        if subject:
            rows = conn.execute(
                "SELECT * FROM rag_documents WHERE LOWER(subject) = LOWER(?) ORDER BY id DESC",
                (subject,),
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM rag_documents ORDER BY id DESC").fetchall()
    return [dict(r) for r in rows]


def save_schedule(plan: dict[str, Any]) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO schedules (plan_json, created_at) VALUES (?, ?)",
            (json.dumps(plan), _now()),
        )
        return int(cur.lastrowid)


def get_latest_schedule() -> dict[str, Any] | None:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM schedules ORDER BY id DESC LIMIT 1"
        ).fetchone()
    if not row:
        return None
    return {
        "id": row["id"],
        "created_at": row["created_at"],
        "plan": json.loads(row["plan_json"]),
    }
