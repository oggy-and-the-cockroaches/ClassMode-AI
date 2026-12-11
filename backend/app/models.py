from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field


class LectureCaptureRequest(BaseModel):
    mode: Literal["offline", "online"] = "offline"
    subject: str = Field(..., min_length=1, max_length=120)
    transcript: str = Field(..., min_length=1)
    board_ocr: str = ""
    language_hint: str = "Hinglish"
    confusion_timestamps: list[str] = Field(default_factory=list)


class ConfusionMarkRequest(BaseModel):
    lecture_id: Optional[int] = None
    subject: str = Field(..., min_length=1, max_length=120)
    topic: str = Field(..., min_length=1, max_length=200)
    timestamp_label: str = "00:15"
    note: str = ""


class CatchMeUpRequest(BaseModel):
    subject: str = Field(..., min_length=1, max_length=120)
    recent_transcript: str = Field(..., min_length=1)
    slide_ocr: str = ""
    platform: str = "YouTube / Meet"


class ConceptQuestion(BaseModel):
    question: str
    options: list[str]
    correct_index: int
    explanation: str


class CatchMeUpResponse(BaseModel):
    summary_bullets: list[str]
    key_terms: list[str]
    concept_check: list[ConceptQuestion]


class ExamDateItem(BaseModel):
    subject: str = Field(..., min_length=1, max_length=120)
    exam_date: str = Field(..., description="ISO date YYYY-MM-DD")
    syllabus_topics: list[str] = Field(default_factory=list)


class ScheduleRequest(BaseModel):
    exams: list[ExamDateItem]
    daily_hours: float = Field(default=3.0, ge=0.5, le=14.0)


class TutorRequest(BaseModel):
    question: str = Field(..., min_length=1)
    subject: Optional[str] = None
    style: Literal["eli5", "hinglish", "standard"] = "hinglish"
    include_drill: bool = True
