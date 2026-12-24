"""Application factory. Run with: uvicorn app.main:app"""
from __future__ import annotations

import logging
import time

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.dependencies import DbSession
from app.core.errors import error_response, register_error_handlers

logger = logging.getLogger("syncx")
MAX_BODY_BYTES = 256 * 1024


def create_app() -> FastAPI:
    settings = get_settings()
    logging.basicConfig(level=settings.log_level.upper(), format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    docs = settings.enable_docs
    app = FastAPI(title="SyncX Coaching Chatbot API", version="1.0.0",
                  docs_url="/docs" if docs else None, redoc_url=None,
                  openapi_url="/openapi.json" if docs else None)
    register_error_handlers(app)

    @app.middleware("http")
    async def guard_and_log(request: Request, call_next):
        started = time.perf_counter()
        length = request.headers.get("content-length", "0")
        if not length.isdigit() or int(length) > MAX_BODY_BYTES:
            response = error_response(413, "payload_too_large", "Request body is too large")
        else:
            try:
                response = await call_next(request)
            except Exception:  # never leak internals; the traceback stays in the server log
                logger.exception("Unhandled error on %s %s", request.method, request.url.path)
                response = error_response(500, "internal_error", "Something went wrong. Please try again.")
        response.headers["X-Content-Type-Options"] = "nosniff"
        if request.url.path.startswith("/api/v1/admin"):
            response.headers["Cache-Control"] = "no-store"
        # Method, path and timing only: no bodies, tokens or query strings.
        logger.info("%s %s %s %.0fms", request.method, request.url.path, response.status_code,
                    (time.perf_counter() - started) * 1000)
        return response

    # Added last so it wraps everything, including error responses.
    app.add_middleware(CORSMiddleware, allow_origins=settings.cors_list, allow_credentials=False,
                       allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
                       allow_headers=["Authorization", "Content-Type"], expose_headers=["Retry-After"])

    @app.get("/health", tags=["system"])
    def health(db: DbSession):
        db.execute(text("SELECT 1"))
        return {"success": True, "data": {"status": "ok"}}

    app.include_router(api_router)
    return app


app = create_app()
