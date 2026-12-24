import pytest
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError

from app.models import FAQ, Batch, Course, Institute, KnowledgeEntry
from scripts.import_data import import_data
from tests.conftest import DATA, TODAY


def test_connection(db):
    assert db.execute(text("SELECT 1")).scalar() == 1


def test_institute_creation(db):
    db.add(Institute(name="New", slug="new-one"))
    db.commit()
    assert db.scalar(select(Institute.name).where(Institute.slug == "new-one")) == "New"


def test_import_counts_and_is_idempotent(db):
    def counts():
        return [db.scalar(select(func.count()).select_from(m)) for m in (Institute, Course, Batch, FAQ, KnowledgeEntry)]
    before = counts()
    import_data(db, DATA, today=TODAY)
    assert counts() == before == [2, 27, 67, 82, 12]


def test_import_keeps_admin_edits_unless_update(db):
    course = db.scalar(select(Course).where(Course.code == "SCH-06"))
    course.fee_monthly = 1
    db.commit()
    import_data(db, DATA, today=TODAY)
    db.refresh(course)
    assert course.fee_monthly == 1
    import_data(db, DATA, update=True, today=TODAY)
    db.refresh(course)
    assert course.fee_monthly == 3500


def test_every_course_total_matches_its_fee_parts():
    for c in DATA["courses"]:
        once = sum(c[f"fee_{k}"] for k in ("admission", "registration", "materials", "exam", "lab"))
        assert c["fee_monthly"] * c["duration_months"] + once == c["total_estimated_cost"], c["code"]
        assert c["source_page"] and c["source_reference"]


def test_batch_cannot_point_at_another_institutes_course(db):
    other = db.scalar(select(Institute).where(Institute.slug == "other-academy"))
    course = db.scalar(select(Course).where(Course.code == "SCH-06"))
    from datetime import time
    db.add(Batch(institute_id=other.id, course_id=course.id, name="X", days="Mon",
                 start_time=time(1), end_time=time(2)))
    with pytest.raises(IntegrityError):
        db.commit()
