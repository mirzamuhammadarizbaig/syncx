from __future__ import annotations

from datetime import datetime, timezone
from typing import Annotated, ClassVar, Generic, TypeVar

from pydantic import AfterValidator, BaseModel, ConfigDict, model_validator

T = TypeVar("T")

# SQLite drops the timezone; every stored time is UTC, so say so in responses.
UTCDateTime = Annotated[datetime, AfterValidator(
    lambda d: d.astimezone(timezone.utc) if d.tzinfo else d.replace(tzinfo=timezone.utc))]


class InputModel(BaseModel):
    """Unknown fields are rejected, so a client cannot smuggle in institute_id and the like."""
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class PatchModel(InputModel):
    """Partial update: omit a field to keep it; null is only allowed where listed."""
    nullable: ClassVar[frozenset[str]] = frozenset()

    @model_validator(mode="after")
    def no_illegal_nulls(self) -> "PatchModel":
        bad = [f for f in self.model_fields_set if getattr(self, f) is None and f not in self.nullable]
        if bad:
            raise ValueError(f"these fields cannot be null: {', '.join(sorted(bad))}")
        return self


class OutputModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class Envelope(BaseModel, Generic[T]):
    success: bool = True
    data: T


class PageMeta(BaseModel):
    total: int
    limit: int
    offset: int


class Page(BaseModel, Generic[T]):
    success: bool = True
    data: list[T]
    meta: PageMeta
