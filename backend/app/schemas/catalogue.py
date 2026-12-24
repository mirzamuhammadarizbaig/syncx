"""Institute, course, batch, FAQ and knowledge-base schemas."""
from __future__ import annotations

from datetime import date, time
from typing import Annotated, Literal

from pydantic import EmailStr, Field, StringConstraints, model_validator

from app.schemas.common import UTCDateTime, InputModel, OutputModel, PatchModel

Short = Annotated[str, StringConstraints(max_length=200)]
Line = Annotated[str, StringConstraints(max_length=300)]
Required = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Phrase = Annotated[str, StringConstraints(min_length=1, max_length=200)]
Money = Annotated[int, Field(ge=0, le=100_000_000)]
BatchStatus = Literal["scheduled", "full", "cancelled"]


class InstituteOut(OutputModel):
    name: str
    slug: str
    description: str
    address: str
    phone: str
    email: str
    website: str
    operating_hours: str
    contacts: dict[str, str]


class InstituteUpdate(PatchModel):
    name: Required | None = None
    description: Annotated[str, StringConstraints(max_length=2000)] | None = None
    address: Line | None = None
    phone: Short | None = None
    email: EmailStr | None = None
    website: Short | None = None
    operating_hours: Line | None = None
    contacts: dict[str, Line] | None = None


class BatchOut(OutputModel):
    id: int
    course_id: int
    name: str
    days: str
    start_time: time
    end_time: time
    start_date: date | None
    available_seats: int | None
    status: str


class CourseOut(OutputModel):
    id: int
    code: str
    name: str
    group_name: str
    description: str
    duration: str
    duration_months: int | None
    fee_monthly: int | None
    fee_admission: int | None
    fee_registration: int | None
    fee_materials: int | None
    fee_exam: int | None
    fee_lab: int | None
    fee_deposit: int | None
    total_estimated_cost: int | None
    due_at_joining: int | None
    currency: str
    eligibility: str
    subjects: list[str]
    syllabus: dict[str, str]
    weekly_timetable: dict[str, list[str]]
    certificate: str
    intake_dates: list[date]
    is_available: bool
    source_reference: str
    source_page: int | None
    batches: list[BatchOut]


class AdminCourseOut(CourseOut):
    facets: dict
    aliases: list[str]
    created_at: UTCDateTime
    updated_at: UTCDateTime


class CourseFields(PatchModel):
    nullable = frozenset({"duration_months", "fee_monthly", "fee_admission", "fee_registration", "fee_materials",
                          "fee_exam", "fee_lab", "fee_deposit", "total_estimated_cost", "due_at_joining"})
    group_name: Annotated[str, StringConstraints(max_length=100)] | None = None
    description: Annotated[str, StringConstraints(max_length=4000)] | None = None
    duration: Annotated[str, StringConstraints(max_length=100)] | None = None
    duration_months: Annotated[int, Field(ge=1, le=120)] | None = None
    fee_monthly: Money | None = None
    fee_admission: Money | None = None
    fee_registration: Money | None = None
    fee_materials: Money | None = None
    fee_exam: Money | None = None
    fee_lab: Money | None = None
    fee_deposit: Money | None = None
    total_estimated_cost: Money | None = None
    due_at_joining: Money | None = None
    currency: Annotated[str, StringConstraints(min_length=1, max_length=8)] | None = None
    eligibility: Line | None = None
    subjects: Annotated[list[Phrase], Field(max_length=50)] | None = None
    syllabus: dict[str, Annotated[str, StringConstraints(max_length=2000)]] | None = None
    weekly_timetable: dict[str, list[Phrase]] | None = None
    certificate: Line | None = None
    intake_dates: Annotated[list[date], Field(max_length=50)] | None = None
    facets: dict[Literal["grade", "stream", "level"], int | str] | None = None
    aliases: Annotated[list[Phrase], Field(max_length=30)] | None = None
    is_available: bool | None = None

    @model_validator(mode="after")
    def grade_is_number(self) -> "CourseFields":
        if self.facets and "grade" in self.facets and not isinstance(self.facets["grade"], int):
            raise ValueError("facets.grade must be an integer")
        return self


class CourseCreate(CourseFields):
    code: Annotated[str, StringConstraints(min_length=1, max_length=40, pattern=r"^[A-Za-z0-9._-]+$")]
    name: Required


class CourseUpdate(CourseFields):
    code: Annotated[str, StringConstraints(min_length=1, max_length=40, pattern=r"^[A-Za-z0-9._-]+$")] | None = None
    name: Required | None = None


class BatchCreate(InputModel):
    course_id: int
    name: Annotated[str, StringConstraints(min_length=1, max_length=80)]
    days: Annotated[str, StringConstraints(min_length=1, max_length=80)]
    start_time: time
    end_time: time
    start_date: date | None = None
    available_seats: Annotated[int, Field(ge=0, le=100_000)] | None = None
    status: BatchStatus = "scheduled"

    @model_validator(mode="after")
    def time_order(self) -> "BatchCreate":
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be after start_time")
        return self


class BatchUpdate(PatchModel):
    nullable = frozenset({"start_date", "available_seats"})
    name: Annotated[str, StringConstraints(min_length=1, max_length=80)] | None = None
    days: Annotated[str, StringConstraints(min_length=1, max_length=80)] | None = None
    start_time: time | None = None
    end_time: time | None = None
    start_date: date | None = None
    available_seats: Annotated[int, Field(ge=0, le=100_000)] | None = None
    status: BatchStatus | None = None


class PublicFAQOut(OutputModel):
    id: int
    question: str
    answer: str
    category: str
    source_reference: str


class AdminFAQOut(PublicFAQOut):
    course_id: int | None
    keywords: list[str]
    alternatives: list[str]
    source_page: int | None
    is_public: bool
    is_active: bool
    created_at: UTCDateTime
    updated_at: UTCDateTime


Answer = Annotated[str, StringConstraints(min_length=1, max_length=4000)]
Keywords = Annotated[list[Phrase], Field(max_length=30)]


class FAQCreate(InputModel):
    question: Annotated[str, StringConstraints(min_length=3, max_length=300)]
    answer: Answer
    category: Annotated[str, StringConstraints(min_length=1, max_length=60)] = "general"
    keywords: Keywords = Field(default_factory=list)
    alternatives: Keywords = Field(default_factory=list)
    course_id: int | None = None
    source_reference: Short = "Added by admin"
    source_page: Annotated[int, Field(ge=1)] | None = None
    is_public: bool = True
    is_active: bool = True


class FAQUpdate(PatchModel):
    nullable = frozenset({"course_id", "source_page"})
    question: Annotated[str, StringConstraints(min_length=3, max_length=300)] | None = None
    answer: Answer | None = None
    category: Annotated[str, StringConstraints(min_length=1, max_length=60)] | None = None
    keywords: Keywords | None = None
    alternatives: Keywords | None = None
    course_id: int | None = None
    source_reference: Short | None = None
    source_page: Annotated[int, Field(ge=1)] | None = None
    is_public: bool | None = None
    is_active: bool | None = None


class KnowledgeOut(OutputModel):
    id: int
    title: str
    content: str
    category: str
    source_document: str
    source_page: int | None
    updated_at: UTCDateTime


class KnowledgeCreate(InputModel):
    title: Required
    content: Annotated[str, StringConstraints(min_length=1, max_length=20_000)]
    category: Annotated[str, StringConstraints(min_length=1, max_length=60)] = "general"
    source_document: Short = "Added by admin"
    source_page: Annotated[int, Field(ge=1)] | None = None


class KnowledgeUpdate(PatchModel):
    nullable = frozenset({"source_page"})
    title: Required | None = None
    content: Annotated[str, StringConstraints(min_length=1, max_length=20_000)] | None = None
    category: Annotated[str, StringConstraints(min_length=1, max_length=60)] | None = None
    source_document: Short | None = None
    source_page: Annotated[int, Field(ge=1)] | None = None
