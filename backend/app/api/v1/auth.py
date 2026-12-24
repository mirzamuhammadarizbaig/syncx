from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select

from app.core.config import get_settings
from app.core.dependencies import CurrentAdmin, DbSession
from app.core.errors import APIError
from app.core.rate_limit import login_limit
from app.core.security import DUMMY_HASH, create_access_token, verify_password
from app.models import Admin
from app.schemas.auth import AdminOut, LoginRequest, TokenOut
from app.schemas.common import Envelope

router = APIRouter(prefix="/admin", tags=["admin: auth"])


@router.post("/auth/login", response_model=Envelope[TokenOut], dependencies=[Depends(login_limit)])
def login(body: LoginRequest, db: DbSession):
    admin = db.scalar(select(Admin).where(Admin.email == body.email.lower()))
    valid = verify_password(body.password, admin.hashed_password if admin else DUMMY_HASH)
    if not (admin and valid and admin.is_active):
        raise APIError(401, "invalid_credentials", "Incorrect email or password")
    return {"data": TokenOut(access_token=create_access_token(admin.id, admin.institute_id),
                             expires_in=get_settings().access_token_minutes * 60)}


@router.get("/me", response_model=Envelope[AdminOut])
def me(admin: CurrentAdmin):
    return {"data": admin}
