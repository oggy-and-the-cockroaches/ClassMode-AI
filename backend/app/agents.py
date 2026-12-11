from __future__ import annotations

import re
from datetime import date, datetime
from typing import Any

from . import ai_client, db, rag
from .models import CatchMeUpRequest, LectureCaptureRequest, ScheduleRequest, TutorRequest


def _split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+|\n+", text.strip())
    return [p.strip() for p in parts if len(p.strip()) > 6]


def _extract_keywords(text: str, limit: int = 5) -> list[str]:
    stop = {
        "the", "and", "for", "that", "with", "this", "from", "are", "was", "have",
        "hai", "ko", "ki", "ka", "ke", "mein", "aur", "se", "to", "is", "in",
        "we", "you", "they", "what", "when", "how", "why", "can", "will", "not",
        "into", "about", "today", "class", "lecture", "topic", "dekho", "samjho",
    }
    words = re.findall(r"[A-Za-z][A-Za-z0-9_-]{2,}", text)
    seen: list[str] = []
    for w in words:
        lw = w.lower()
        if lw not in stop and lw not in [s.lower() for s in seen]:
            seen.append(w)
        if len(seen) >= limit:
            break
    return seen


async def run_capture_summarizer_agent(req: LectureCaptureRequest) -> dict[str, Any]:
    """Agent 1: Converts Hinglish/English lecture + whiteboard OCR into structured notes."""
    system_prompt = (
        "You are ClassMode AI's Capture & Summarizer Agent for Indian students. "
        "Convert Hinglish/English lecture transcripts and whiteboard OCR into clean JSON with keys: "
        "title (str), key_points (list[str]), formulas_or_definitions (list[str]), "
        "confused_topics (list[str]), action_items (list[str]). Return JSON only."
    )
    user_prompt = (
        f"Mode: {req.mode}\nSubject: {req.subject}\nLanguage Hint: {req.language_hint}\n"
        f"Confusion Timestamps: {req.confusion_timestamps}\n"
        f"Whiteboard OCR:\n{req.board_ocr}\n\nTranscript:\n{req.transcript}"
    )
    ai_res = await ai_client.call_openrouter_json(system_prompt, user_prompt)
    if ai_res and "key_points" in ai_res:
        return ai_res

    sentences = _split_sentences(req.transcript)
    board_lines = [l.strip() for l in req.board_ocr.splitlines() if l.strip()]
    keywords = _extract_keywords(req.transcript + " " + req.board_ocr, limit=4)
    title = f"{req.subject}: {', '.join(keywords[:2])}" if keywords else f"{req.subject} Lecture Notes"

    key_points = sentences[:4] if sentences else [req.transcript[:160]]
    formulas = [
        line for line in board_lines if any(sym in line for sym in ("=", "->", "O(", "∑", ":"))
    ] or board_lines[:3]

    confused = [
        f"Review timestamp {ts} ({keywords[0] if keywords else req.subject})"
        for ts in req.confusion_timestamps
    ]

    return {
        "title": title,
        "key_points": key_points,
        "formulas_or_definitions": formulas,
        "confused_topics": confused,
        "action_items": [
            f"Revise {keywords[0]} in Tutor mode" if keywords else f"Revise {req.subject} notes",
            "Complete 2-question active recall check",
        ],
    }


async def run_catch_me_up_agent(req: CatchMeUpRequest) -> dict[str, Any]:
    """Online Class Overlay: Instant 30-sec 'Catch Me Up' summary + 2-question check."""
    system_prompt = (
        "You are ClassMode AI's Online Overlay Agent. Produce JSON with keys: "
        "summary_bullets (list of 3 short strings), key_terms (list of 3-5 strings), "
        "concept_check (list of 2 objects with question, options[4], correct_index, explanation). "
        "Return JSON only."
    )
    user_prompt = (
        f"Platform: {req.platform}\nSubject: {req.subject}\n"
        f"Slide OCR: {req.slide_ocr}\nRecent Audio: {req.recent_transcript}"
    )
    ai_res = await ai_client.call_openrouter_json(system_prompt, user_prompt)
    if ai_res and "summary_bullets" in ai_res and "concept_check" in ai_res:
        return ai_res

    sentences = _split_sentences(req.recent_transcript)
    terms = _extract_keywords(req.recent_transcript + " " + req.slide_ocr, limit=4)
    main_term = terms[0] if terms else req.subject

    bullets = sentences[:3] if len(sentences) >= 2 else [
        f"Covered core concept of {main_term} in {req.subject}.",
        f"Slide focus: {req.slide_ocr[:100]}" if req.slide_ocr else f"Live explanation on {req.platform}.",
        "Ready for quick 2-question active recall check.",
    ]

    concept_check = [
        {
            "question": f"Which concept was the primary focus in this {req.subject} segment?",
            "options": [
                main_term,
                "Unrelated legacy protocol",
                "Manual hardware reset",
                "None of the above",
            ],
            "correct_index": 0,
            "explanation": f"The lecture segment centered on {main_term} within {req.subject}.",
        },
        {
            "question": f"What is the best next step if {main_term} feels unclear?",
            "options": [
                "Skip the topic until exam morning",
                "Tap 'Mark Confusion' so Exam Scheduler prioritizes it",
                "Close the lecture without saving notes",
                "Ignore syllabus PDFs",
            ],
            "correct_index": 1,
            "explanation": "Marking confusion tags the topic for your adaptive exam timetable and ELI5 Tutor.",
        },
    ]

    return {
        "summary_bullets": bullets,
        "key_terms": terms or [req.subject],
        "concept_check": concept_check,
    }


async def run_exam_scheduler_agent(req: ScheduleRequest) -> dict[str, Any]:
    """Agent 2: Builds adaptive daily study timetable from exam dates + 'Confused' marks."""
    open_confusions = db.list_confusion_marks(include_resolved=False)

    system_prompt = (
        "You are ClassMode AI's Exam Scheduler Agent. Given exam dates, syllabus topics, "
        "and open confusion marks, return JSON with keys: "
        "strategy_summary (str), daily_plan (list of objects: date, subject, focus_topic, "
        "hours, priority ('HIGH'|'MEDIUM'), is_confused_topic (bool), os_focus_alert (str)). "
        "Return JSON only."
    )
    user_prompt = (
        f"Daily Hours: {req.daily_hours}\n"
        f"Exams: {[e.model_dump() for e in req.exams]}\n"
        f"Open Confusion Marks: {open_confusions}"
    )
    ai_res = await ai_client.call_openrouter_json(system_prompt, user_prompt)
    if ai_res and "daily_plan" in ai_res:
        return ai_res

    today = date.today()
    confused_by_subject: dict[str, list[str]] = {}
    for c in open_confusions:
        confused_by_subject.setdefault(c["subject"].lower(), []).append(c["topic"])

    daily_plan: list[dict[str, Any]] = []
    sorted_exams = sorted(req.exams, key=lambda e: e.exam_date)

    for idx, exam in enumerate(sorted_exams):
        try:
            ex_date = datetime.strptime(exam.exam_date, "%Y-%m-%d").date()
            days_left = max((ex_date - today).days, 1)
        except ValueError:
            days_left = 7 + idx * 2

        confused_topics = confused_by_subject.get(exam.subject.lower(), [])
        all_topics = list(dict.fromkeys(confused_topics + exam.syllabus_topics))
        if not all_topics:
            all_topics = [f"{exam.subject} Core Revision"]

        for t_idx, topic in enumerate(all_topics[:4]):
            is_confused = topic in confused_topics
            priority = "HIGH" if (is_confused or days_left <= 5) else "MEDIUM"
            alloc_hours = round(
                min(req.daily_hours, max(0.75, req.daily_hours * (0.55 if is_confused else 0.35))),
                2,
            )
            daily_plan.append(
                {
                    "day_slot": f"Day {len(daily_plan) + 1}",
                    "exam_date": exam.exam_date,
                    "days_left": days_left,
                    "subject": exam.subject,
                    "focus_topic": topic,
                    "hours": alloc_hours,
                    "priority": priority,
                    "is_confused_topic": is_confused,
                    "os_focus_alert": "19:00 Auto-DND ClassMode Revision",
                }
            )

    return {
        "strategy_summary": (
            f"Prioritized {len(open_confusions)} 'Mark Confusion' topic(s) across "
            f"{len(sorted_exams)} upcoming exam(s) at {req.daily_hours} hrs/day."
        ),
        "daily_plan": daily_plan,
    }


async def run_tutor_agent(req: TutorRequest) -> dict[str, Any]:
    """Agent 3: Grounded AI Exam Tutor (ELI5 / Hinglish / Standard) + MCQ/Oral drill."""
    chunks = rag.retrieve_relevant_chunks(req.question, subject=req.subject, top_k=4)
    context_text = "\n\n".join(
        f"[{c['source_type'].upper()}: {c['source_name']}] {c['content']}" for c in chunks
    )

    style_instruction = {
        "eli5": "Explain like I am 10 years old using simple everyday analogies.",
        "hinglish": "Explain in friendly Hinglish (Hindi + English mix) like a helpful senior.",
        "standard": "Explain clearly and concisely in structured academic English.",
    }[req.style]

    system_prompt = (
        f"You are ClassMode AI's Grounded Exam Tutor. {style_instruction} "
        "Answer ONLY using the provided student notes and PDFs. If context is thin, state what is missing. "
        "Return JSON with keys: answer (str), key_takeaways (list[str]), "
        "oral_prompt (str), mcq (object with question, options[4], correct_index, explanation). "
        "Return JSON only."
    )
    user_prompt = f"Question: {req.question}\n\nRetrieved Student Context:\n{context_text or 'No documents indexed yet.'}"

    ai_res = await ai_client.call_openrouter_json(system_prompt, user_prompt)
    if ai_res and "answer" in ai_res:
        ai_res["citations"] = [
            {"source_type": c["source_type"], "source_name": c["source_name"], "score": c["score"]}
            for c in chunks
        ]
        return ai_res

    if not chunks:
        return {
            "answer": (
                "Abhi tak is topic par koi class note ya PDF indexed nahi hai. "
                "Please capture a lecture or upload a syllabus PDF first so I can teach strictly from your material."
            ),
            "key_takeaways": ["Upload a syllabus PDF or capture a lecture to ground the tutor."],
            "oral_prompt": f"In 2 sentences, what do you already know about '{req.question}'?",
            "mcq": None,
            "citations": [],
        }

    top_snippet = chunks[0]["content"][:320]
    if req.style == "hinglish":
        answer = (
            f"Simple Hinglish mein samjho ({chunks[0]['source_name']} ke basis par): "
            f"{top_snippet}... Main point yeh hai ki exam mein definition ke saath ek real example zaroor likhna."
        )
    elif req.style == "eli5":
        answer = (
            f"Think of it super simply (from {chunks[0]['source_name']}): "
            f"{top_snippet}... Imagine breaking a big problem into tiny predictable steps!"
        )
    else:
        answer = f"Grounded in {chunks[0]['source_name']}: {top_snippet}"

    takeaways = [c["content"][:110].strip() + "..." for c in chunks[:3]]
    mcq = None
    if req.include_drill:
        mcq = {
            "question": f"According to {chunks[0]['source_name']}, which statement best matches '{req.question}'?",
            "options": [
                chunks[0]["content"][:75].strip() + "...",
                "It bypasses all syllabus constraints",
                "It only applies outside computer/exam workflows",
                "None of the above",
            ],
            "correct_index": 0,
            "explanation": f"Directly grounded in {chunks[0]['source_name']}.",
        }

    return {
        "answer": answer,
        "key_takeaways": takeaways,
        "oral_prompt": f"Explain '{req.question}' aloud in 30 seconds using one example from {chunks[0]['source_name']}.",
        "mcq": mcq,
        "citations": [
            {"source_type": c["source_type"], "source_name": c["source_name"], "score": c["score"]}
            for c in chunks
        ],
    }
