"""Endpoints students use. No authentication; rate limited."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from app.core.dependencies import DbSession
from app.core.rate_limit import chat_limit, public_limit
from app.models import FAQ, Course
from app.schemas.catalogue import CourseOut, InstituteOut, PublicFAQOut
from app.schemas.chat import ChatRequest, ChatResponse, Source
from app.schemas.common import Envelope, Page, PageMeta
from app.services.chatbot_service import handle_message
from app.services.knowledge_service import get_institute_by_slug

router = APIRouter()


@router.get("/institutes/{slug}", response_model=Envelope[InstituteOut], dependencies=[Depends(public_limit)],
            tags=["public"])
def institute_info(slug: str, db: DbSession):
    return {"data": get_institute_by_slug(db, slug)}


@router.get("/institutes/{slug}/courses", response_model=Envelope[list[CourseOut]],
            dependencies=[Depends(public_limit)], tags=["public"])
def institute_courses(slug: str, db: DbSession):
    institute = get_institute_by_slug(db, slug)
    courses = db.scalars(select(Course).options(selectinload(Course.batches))
                         .where(Course.institute_id == institute.id, Course.is_available).order_by(Course.id)).all()
    return {"data": courses}


@router.get("/institutes/{slug}/faqs", response_model=Page[PublicFAQOut], dependencies=[Depends(public_limit)],
            tags=["public"])
def institute_faqs(slug: str, db: DbSession, category: str | None = Query(None, max_length=60),
                   limit: int = Query(100, ge=1, le=200), offset: int = Query(0, ge=0)):
    institute = get_institute_by_slug(db, slug)
    filters = [FAQ.institute_id == institute.id, FAQ.is_public, FAQ.is_active]
    if category:
        filters.append(FAQ.category == category)
    total = db.scalar(select(func.count()).select_from(FAQ).where(*filters)) or 0
    rows = db.scalars(select(FAQ).where(*filters).order_by(FAQ.id).limit(limit).offset(offset)).all()
    return {"data": rows, "meta": PageMeta(total=total, limit=limit, offset=offset)}


@router.post("/chat", response_model=ChatResponse, dependencies=[Depends(chat_limit)], tags=["chat"])
def chat(body: ChatRequest, db: DbSession) -> ChatResponse:
    session, reply = handle_message(db, body.institute_slug, body.session_id, body.message)
    source = None
    if reply.source_type and reply.source_reference:
        source = Source(type=reply.source_type, reference=reply.source_reference, page=reply.source_page)
    return ChatResponse(session_id=session.session_identifier, answer=reply.answer, confidence=reply.confidence,
                        matched_category=reply.category, source=source,
                        requires_human_support=reply.requires_human,
                        needs_clarification=reply.needs_clarification, suggestions=reply.suggestions)
