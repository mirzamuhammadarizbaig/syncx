"""Shared FastAPI dependencies: database session and admin authentication."""
from __future__ import annotations

from typing import Annotated

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.errors import APIError
from app.core.security import decode_access_token
from app.database.connection import get_db
from app.models import Admin, AdminRole

DbSession = Annotated[Session, Depends(get_db)]
_bearer = HTTPBearer(auto_error=False)


def get_current_admin(db: DbSession,
                      credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)]) -> Admin:
    unauthorized = APIError(401, "unauthorized", "Valid admin authentication is required",
                            {"WWW-Authenticate": "Bearer"})
    if credentials is None:
        raise unauthorized
    try:
        payload = decode_access_token(credentials.credentials)
        admin = db.get(Admin, int(payload["sub"]))
    except (jwt.PyJWTError, ValueError, KeyError):
        raise unauthorized from None
    # The institute always comes from the database row, never from client input.
    if admin is None or not admin.is_active or admin.institute_id != payload["institute_id"]:
        raise unauthorized
    return admin


CurrentAdmin = Annotated[Admin, Depends(get_current_admin)]


def require_editor(admin: CurrentAdmin) -> Admin:
    if admin.role == AdminRole.VIEWER:
        raise APIError(403, "forbidden", "Your role has read-only access")
    return admin


EditorAdmin = Annotated[Admin, Depends(require_editor)]
