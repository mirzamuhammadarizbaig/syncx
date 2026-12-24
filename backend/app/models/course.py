from __future__ import annotations

from datetime import date, time

from sqlalchemy import JSON, CheckConstraint, ForeignKey, ForeignKeyConstraint, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin

FEE_FIELDS = ("fee_monthly", "fee_admission", "fee_registration", "fee_materials",
              "fee_exam", "fee_lab", "fee_deposit")


class Course(TimestampMixin, Base):
    __tablename__ = "courses"
    __table_args__ = (
        UniqueConstraint("institute_id", "code"),
        UniqueConstraint("id", "institute_id", name="uq_courses_id_institute"),  # target of composite FKs
        CheckConstraint(" AND ".join(f"({f} IS NULL OR {f} >= 0)" for f in FEE_FIELDS), name="fees_non_negative"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    institute_id: Mapped[int] = mapped_column(ForeignKey("institutes.id", ondelete="CASCADE"), index=True)
    code: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(200))
    group_name: Mapped[str] = mapped_column(String(100), default="")
    description: Mapped[str] = mapped_column(Text, default="")
    duration: Mapped[str] = mapped_column(String(100), default="")
    duration_months: Mapped[int | None]
    # NULL means "not published": the bot then says it cannot confirm, never zero.
    fee_monthly: Mapped[int | None]
    fee_admission: Mapped[int | None]
    fee_registration: Mapped[int | None]
    fee_materials: Mapped[int | None]
    fee_exam: Mapped[int | None]
    fee_lab: Mapped[int | None]
    fee_deposit: Mapped[int | None]
    total_estimated_cost: Mapped[int | None]
    due_at_joining: Mapped[int | None]
    currency: Mapped[str] = mapped_column(String(8), default="PKR")
    eligibility: Mapped[str] = mapped_column(String(300), default="")
    subjects: Mapped[list] = mapped_column(JSON, default=list)
    syllabus: Mapped[dict] = mapped_column(JSON, default=dict)
    weekly_timetable: Mapped[dict] = mapped_column(JSON, default=dict)
    certificate: Mapped[str] = mapped_column(String(300), default="")
    intake_dates: Mapped[list] = mapped_column(JSON, default=list)
    facets: Mapped[dict] = mapped_column(JSON, default=dict)
    aliases: Mapped[list] = mapped_column(JSON, default=list)
    is_available: Mapped[bool] = mapped_column(default=True)
    source_reference: Mapped[str] = mapped_column(String(200), default="")
    source_page: Mapped[int | None]

    batches: Mapped[list["Batch"]] = relationship(back_populates="course", cascade="all, delete-orphan",
                                                  order_by="Batch.start_time")


class Batch(TimestampMixin, Base):
    __tablename__ = "batches"
    __table_args__ = (
        UniqueConstraint("course_id", "name"),
        # A batch can only point at a course of the same institute.
        ForeignKeyConstraint(["course_id", "institute_id"], ["courses.id", "courses.institute_id"],
                             ondelete="CASCADE", name="fk_batches_course_same_institute"),
        CheckConstraint("end_time > start_time", name="time_order"),
        CheckConstraint("available_seats IS NULL OR available_seats >= 0", name="seats_non_negative"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    institute_id: Mapped[int] = mapped_column(ForeignKey("institutes.id", ondelete="CASCADE"), index=True)
    course_id: Mapped[int] = mapped_column(index=True)
    name: Mapped[str] = mapped_column(String(80))
    days: Mapped[str] = mapped_column(String(80))
    start_time: Mapped[time]
    end_time: Mapped[time]
    start_date: Mapped[date | None]
    available_seats: Mapped[int | None]
    status: Mapped[str] = mapped_column(String(20), default="scheduled")

    course: Mapped[Course] = relationship(back_populates="batches")
