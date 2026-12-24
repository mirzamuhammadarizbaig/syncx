"""Tenant-scoped helpers: every lookup includes the admin's institute_id."""
from __future__ import annotations

from typing import Any, TypeVar

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import not_found
from app.schemas.common import PageMeta

M = TypeVar("M")


def get_owned(db: Session, model: type[M], row_id: int, institute_id: int, label: str) -> M:
    """Another institute's row looks exactly like a missing one (404, not 403)."""
    row = db.scalar(select(model).where(model.id == row_id, model.institute_id == institute_id))
    if row is None:
        raise not_found(label)
    return row


def page(db: Session, model: Any, institute_id: int, limit: int, offset: int, *filters: Any) -> dict:
    where = [model.institute_id == institute_id, *filters]
    total = db.scalar(select(func.count()).select_from(model).where(*where)) or 0
    rows = db.scalars(select(model).where(*where).order_by(model.id).limit(limit).offset(offset)).all()
    return {"data": rows, "meta": PageMeta(total=total, limit=limit, offset=offset)}


def apply(row: Any, values: dict) -> None:
    for key, value in values.items():
        setattr(row, key, value)
