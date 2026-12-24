from fastapi import APIRouter

from app.api.v1 import admin_catalogue, admin_content, auth, public

api_router = APIRouter(prefix="/api/v1")
for module in (public, auth, admin_catalogue, admin_content):
    api_router.include_router(module.router)
