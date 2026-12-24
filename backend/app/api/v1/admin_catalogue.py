"""Admin management of the institute, courses and batches."""
from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Query, Response
from pydantic import BaseModel
from sqlalchemy import select

from app.api.v1.crud import apply, get_owned, page
from app.core.dependencies import CurrentAdmin, DbSession, EditorAdmin
from app.core.errors import APIError
from app.models import FAQ, Batch, Course, Institute
from app.schemas.catalogue import (AdminCourseOut, BatchCreate, BatchOut, BatchUpdate, CourseCreate,
                                   CourseUpdate, InstituteOut, InstituteUpdate)
from app.schemas.common import Envelope, Page

router = APIRouter(prefix="/admin", tags=["admin: catalogue"])


class CourseUpdateOut(BaseModel):
    success: bool = True
    data: AdminCourseOut
    warnings: list[str]


@router.get("/institute", response_model=Envelope[InstituteOut])
def read_institute(admin: CurrentAdmin, db: DbSession):
    return {"data": db.get(Institute, admin.institute_id)}


@router.patch("/institute", response_model=Envelope[InstituteOut])
def update_institute(body: InstituteUpdate, admin: EditorAdmin, db: DbSession):
    institute = db.get(Institute, admin.institute_id)
    apply(institute, body.model_dump(exclude_unset=True))
    db.commit()
    return {"data": institute}


def _json_ready(values: dict) -> dict:
    if values.get("intake_dates") is not None:
        values["intake_dates"] = sorted(d.isoformat() for d in values["intake_dates"])
    return values


@router.get("/courses", response_model=Page[AdminCourseOut])
def list_courses(admin: CurrentAdmin, db: DbSession, limit: int = Query(100, ge=1, le=200),
                 offset: int = Query(0, ge=0)):
    return page(db, Course, admin.institute_id, limit, offset)


@router.get("/courses/{course_id}", response_model=Envelope[AdminCourseOut])
def read_course(course_id: int, admin: CurrentAdmin, db: DbSession):
    return {"data": get_owned(db, Course, course_id, admin.institute_id, "Course")}


@router.post("/courses", response_model=Envelope[AdminCourseOut], status_code=201)
def create_course(body: CourseCreate, admin: EditorAdmin, db: DbSession):
    values = _json_ready(body.model_dump(exclude_unset=True))
    course = Course(institute_id=admin.institute_id, source_reference="Added by admin", **values)
    db.add(course)
    db.commit()
    return {"data": course}


@router.patch("/courses/{course_id}", response_model=CourseUpdateOut)
def update_course(course_id: int, body: CourseUpdate, admin: EditorAdmin, db: DbSession):
    course = get_owned(db, Course, course_id, admin.institute_id, "Course")
    values = _json_ready(body.model_dump(exclude_unset=True))
    changed = {k for k, v in values.items() if getattr(course, k) != v}
    old_code = course.code
    apply(course, values)
    warnings: list[str] = []
    # FAQ text that quotes this course's old facts would contradict the new row, so switch it off.
    if changed & ({"name", "code", "duration", "eligibility"} | {k for k in changed if k.startswith("fee_")}):
        stale = db.scalars(select(FAQ).where(FAQ.institute_id == admin.institute_id, FAQ.is_active)).all()
        for faq in stale:
            if faq.course_id == course.id:
                faq.is_active = faq.is_public = False
                warnings.append(f"FAQ {faq.id} was deactivated because it quotes this course: {faq.question}")
            elif (faq.category == "course_fee" and faq.course_id is None) or old_code in faq.answer:
                warnings.append(f"Check FAQ {faq.id}, it may quote old values: {faq.question}")
        warnings.append("Check knowledge-base entries and FAQs that mention this course in free text.")
    if any(k.startswith("fee_") for k in changed) and "total_estimated_cost" not in changed:
        warnings.append("total_estimated_cost and due_at_joining are not recalculated. Update them if needed.")
    db.commit()
    return {"data": course, "warnings": warnings}


@router.delete("/courses/{course_id}", status_code=204)
def delete_course(course_id: int, admin: EditorAdmin, db: DbSession) -> Response:
    """Also deletes the course's batches and course-specific FAQs (database cascade)."""
    db.delete(get_owned(db, Course, course_id, admin.institute_id, "Course"))
    db.commit()
    return Response(status_code=204)


def _sync_intake(course: Course, old: date | None, new: date | None, batch_id: int | None) -> None:
    """The bot announces course.intake_dates, so keep it in step with batch start dates."""
    dates = set(course.intake_dates or [])
    if old and not any(b.start_date == old and b.id != batch_id for b in course.batches):
        dates.discard(old.isoformat())
    if new:
        dates.add(new.isoformat())
    course.intake_dates = sorted(dates)


@router.get("/batches", response_model=Page[BatchOut])
def list_batches(admin: CurrentAdmin, db: DbSession, course_id: int | None = None,
                 limit: int = Query(100, ge=1, le=200), offset: int = Query(0, ge=0)):
    filters = [Batch.course_id == course_id] if course_id is not None else []
    return page(db, Batch, admin.institute_id, limit, offset, *filters)


@router.post("/batches", response_model=Envelope[BatchOut], status_code=201)
def create_batch(body: BatchCreate, admin: EditorAdmin, db: DbSession):
    course = get_owned(db, Course, body.course_id, admin.institute_id, "Course")
    batch = Batch(institute_id=admin.institute_id, **body.model_dump())
    if body.start_date:
        _sync_intake(course, None, body.start_date, None)
    db.add(batch)
    db.commit()
    return {"data": batch}


@router.patch("/batches/{batch_id}", response_model=Envelope[BatchOut])
def update_batch(batch_id: int, body: BatchUpdate, admin: EditorAdmin, db: DbSession):
    batch = get_owned(db, Batch, batch_id, admin.institute_id, "Batch")
    values = body.model_dump(exclude_unset=True)
    if values.get("end_time", batch.end_time) <= values.get("start_time", batch.start_time):
        raise APIError(422, "validation_error", "end_time must be after start_time")
    if "start_date" in values and values["start_date"] != batch.start_date:
        _sync_intake(batch.course, batch.start_date, values["start_date"], batch.id)
    apply(batch, values)
    db.commit()
    return {"data": batch}


@router.delete("/batches/{batch_id}", status_code=204)
def delete_batch(batch_id: int, admin: EditorAdmin, db: DbSession) -> Response:
    db.delete(get_owned(db, Batch, batch_id, admin.institute_id, "Batch"))
    db.commit()
    return Response(status_code=204)
