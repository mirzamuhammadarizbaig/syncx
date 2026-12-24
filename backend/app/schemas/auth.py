from __future__ import annotations


from pydantic import BaseModel, EmailStr, Field

from app.models import AdminRole
from app.schemas.common import UTCDateTime, InputModel, OutputModel


class LoginRequest(InputModel):
    model_config = {"extra": "forbid", "str_strip_whitespace": False}
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class AdminOut(OutputModel):
    id: int
    institute_id: int
    name: str
    email: str
    role: AdminRole
    created_at: UTCDateTime
