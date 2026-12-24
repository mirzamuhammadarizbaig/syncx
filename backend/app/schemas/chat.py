from __future__ import annotations

from typing import Annotated

from pydantic import BaseModel, StringConstraints

from app.schemas.common import UTCDateTime, InputModel, OutputModel


class ChatRequest(InputModel):
    institute_slug: Annotated[str, StringConstraints(min_length=1, max_length=80, pattern=r"^[a-z0-9-]+$")]
    session_id: Annotated[str, StringConstraints(max_length=64)] | None = None
    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


class Source(BaseModel):
    type: str
    reference: str
    page: int | None = None


class ChatResponse(BaseModel):
    success: bool = True
    session_id: str
    answer: str
    confidence: float
    matched_category: str | None
    source: Source | None
    requires_human_support: bool
    needs_clarification: bool
    suggestions: list[str]


class MessageOut(OutputModel):
    id: int
    student_message: str
    bot_response: str
    matched_category: str | None
    source_type: str | None
    source_reference: str | None
    confidence: float
    requires_human_support: bool
    created_at: UTCDateTime


class SessionOut(BaseModel):
    id: int
    session_id: str
    created_at: UTCDateTime
    updated_at: UTCDateTime
    message_count: int


class SessionDetail(SessionOut):
    messages: list[MessageOut]


class Stats(BaseModel):
    total_sessions: int
    total_messages: int
    messages_last_7_days: int
    fallback_count: int
    human_support_count: int
    average_confidence: float
    by_category: dict[str, int]
    recent_unanswered: list[str]
