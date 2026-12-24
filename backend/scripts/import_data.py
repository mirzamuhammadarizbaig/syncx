"""Import an institute from JSON. Safe to run repeatedly.

    python -m scripts.import_data                      # demo data
    python -m scripts.import_data path/to/other.json   # another institute
    python -m scripts.import_data --update             # overwrite imported rows with the file's values

Without --update, existing rows are left alone so admin edits are never lost.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from datetime import date, time
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.connection import get_session_factory
from app.models import FAQ, Batch, Course, Institute, KnowledgeEntry

DEFAULT = Path(__file__).resolve().parents[1] / "data/institutes/syncx.json"


def upsert(db: Session, model: type, keys: dict[str, Any], values: dict[str, Any], update: bool,
           stats: Counter) -> Any:
    row = db.scalar(select(model).filter_by(**keys))
    if row is None:
        row = model(**keys, **values)
        db.add(row)
        stats[f"{model.__tablename__} created"] += 1
    elif update:
        for name, value in values.items():
            setattr(row, name, value)
        stats[f"{model.__tablename__} updated"] += 1
    else:
        stats[f"{model.__tablename__} unchanged"] += 1
    db.flush()
    return row


def import_data(db: Session, data: dict, update: bool = False, today: date | None = None) -> Counter:
    """Import everything in one transaction: all of it lands, or none of it."""
    stats: Counter = Counter()
    today = today or date.today()
    info = dict(data["institute"])
    institute = upsert(db, Institute, {"slug": info.pop("slug")}, info, update, stats)
    course_ids: dict[str, int] = {}
    for item in data.get("courses", []):
        item = dict(item)
        code, batches = item.pop("code"), item.pop("batches", [])
        course = upsert(db, Course, {"institute_id": institute.id, "code": code}, item, update, stats)
        course_ids[code] = course.id
        upcoming = sorted(d for d in map(date.fromisoformat, course.intake_dates) if d >= today)
        for batch in batches:
            upsert(db, Batch, {"course_id": course.id, "name": batch["name"]}, {
                "institute_id": institute.id, "days": batch["days"],
                "start_time": time.fromisoformat(batch["start_time"]),
                "end_time": time.fromisoformat(batch["end_time"]),
                "start_date": upcoming[0] if upcoming else None,
                "available_seats": batch.get("available_seats"),
            }, update, stats)
    for item in data.get("faqs", []):
        item = dict(item)
        code = item.pop("course_code", None)
        item.pop("page", None)
        item["course_id"] = course_ids[code] if code else None
        upsert(db, FAQ, {"institute_id": institute.id, "external_key": item.pop("external_key")}, item, update, stats)
    for item in data.get("knowledge", []):
        item = dict(item)
        upsert(db, KnowledgeEntry, {"institute_id": institute.id, "external_key": item.pop("external_key")},
               item, update, stats)
    db.commit()
    return stats


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", nargs="?", type=Path, default=DEFAULT)
    parser.add_argument("--update", action="store_true")
    args = parser.parse_args()
    with get_session_factory()() as db:
        stats = import_data(db, json.loads(args.file.read_text(encoding="utf-8")), args.update)
    for key, count in sorted(stats.items()):
        print(f"{key}: {count}")


if __name__ == "__main__":
    main()
