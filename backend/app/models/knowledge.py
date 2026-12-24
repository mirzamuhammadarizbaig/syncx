from __future__ import annotations

from sqlalchemy import JSON, ForeignKey, ForeignKeyConstraint, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin


class FAQ(TimestampMixin, Base):
    __tablename__ = "faqs"
    __table_args__ = (
        UniqueConstraint("institute_id", "external_key"),
        ForeignKeyConstraint(["course_id", "institute_id"], ["courses.id", "courses.institute_id"],
                             ondelete="CASCADE", name="fk_faqs_course_same_institute"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    institute_id: Mapped[int] = mapped_column(ForeignKey("institutes.id", ondelete="CASCADE"), index=True)
    course_id: Mapped[int | None] = mapped_column(index=True)  # set when the answer quotes one course
    external_key: Mapped[str | None] = mapped_column(String(80))  # makes re-imports idempotent
    question: Mapped[str] = mapped_column(String(300))
    answer: Mapped[str] = mapped_column(Text)
    category: Mapped[str] = mapped_column(String(60), default="general", index=True)
    keywords: Mapped[list] = mapped_column(JSON, default=list)
    alternatives: Mapped[list] = mapped_column(JSON, default=list)
    source_reference: Mapped[str] = mapped_column(String(200), default="")
    source_page: Mapped[int | None]
    is_public: Mapped[bool] = mapped_column(default=True)
    is_active: Mapped[bool] = mapped_column(default=True)


class KnowledgeEntry(TimestampMixin, Base):
    __tablename__ = "knowledge_entries"
    __table_args__ = (UniqueConstraint("institute_id", "external_key"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    institute_id: Mapped[int] = mapped_column(ForeignKey("institutes.id", ondelete="CASCADE"), index=True)
    external_key: Mapped[str | None] = mapped_column(String(80))
    title: Mapped[str] = mapped_column(String(200))
    content: Mapped[str] = mapped_column(Text)
    category: Mapped[str] = mapped_column(String(60), default="general", index=True)
    source_document: Mapped[str] = mapped_column(String(200), default="")
    source_page: Mapped[int | None]
