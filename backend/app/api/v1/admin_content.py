"""Admin management of FAQs and knowledge-base entries, plus chat history and statistics."""
from __future__ import annotations

from datetime import timedelta

from fastapi import APIRouter, Query, Response
from sqlalchemy import func, select

from app.api.v1.crud import apply, get_owned, page
from app.core.dependencies import CurrentAdmin, DbSession, EditorAdmin
from app.database.base import utcnow
from app.models import FAQ, ChatMessage, ChatSession, Course, KnowledgeEntry
from app.schemas.catalogue import (AdminFAQOut, FAQCreate, FAQUpdate, KnowledgeCreate, KnowledgeOut,
                                   KnowledgeUpdate)
from app.schemas.chat import MessageOut, SessionDetail, SessionOut, Stats
from app.schemas.common import Envelope, Page, PageMeta

router = APIRouter(prefix="/admin", tags=["admin: content"])


@router.get("/faqs", response_model=Page[AdminFAQOut])
def list_faqs(admin: CurrentAdmin, db: DbSession, category: str | None = None,
              limit: int = Query(100, ge=1, le=200), offset: int = Query(0, ge=0)):
    filters = [FAQ.category == category] if category else []
    return page(db, FAQ, admin.institute_id, limit, offset, *filters)


@router.post("/faqs", response_model=Envelope[AdminFAQOut], status_code=201)
def create_faq(body: FAQCreate, admin: EditorAdmin, db: DbSession):
    if body.course_id is not None:
        get_owned(db, Course, body.course_id, admin.institute_id, "Course")
    faq = FAQ(institute_id=admin.institute_id, **body.model_dump())
    db.add(faq)
    db.commit()
    return {"data": faq}


@router.patch("/faqs/{faq_id}", response_model=Envelope[AdminFAQOut])
def update_faq(faq_id: int, body: FAQUpdate, admin: EditorAdmin, db: DbSession):
    faq = get_owned(db, FAQ, faq_id, admin.institute_id, "FAQ")
    values = body.model_dump(exclude_unset=True)
    if values.get("course_id") is not None:
        get_owned(db, Course, values["course_id"], admin.institute_id, "Course")
    apply(faq, values)
    db.commit()
    return {"data": faq}


@router.delete("/faqs/{faq_id}", status_code=204)
def delete_faq(faq_id: int, admin: EditorAdmin, db: DbSession) -> Response:
    db.delete(get_owned(db, FAQ, faq_id, admin.institute_id, "FAQ"))
    db.commit()
    return Response(status_code=204)


@router.get("/knowledge", response_model=Page[KnowledgeOut])
def list_knowledge(admin: CurrentAdmin, db: DbSession, limit: int = Query(100, ge=1, le=200),
                   offset: int = Query(0, ge=0)):
    return page(db, KnowledgeEntry, admin.institute_id, limit, offset)


@router.post("/knowledge", response_model=Envelope[KnowledgeOut], status_code=201)
def create_knowledge(body: KnowledgeCreate, admin: EditorAdmin, db: DbSession):
    entry = KnowledgeEntry(institute_id=admin.institute_id, **body.model_dump())
    db.add(entry)
    db.commit()
    return {"data": entry}


@router.patch("/knowledge/{entry_id}", response_model=Envelope[KnowledgeOut])
def update_knowledge(entry_id: int, body: KnowledgeUpdate, admin: EditorAdmin, db: DbSession):
    entry = get_owned(db, KnowledgeEntry, entry_id, admin.institute_id, "Knowledge entry")
    apply(entry, body.model_dump(exclude_unset=True))
    db.commit()
    return {"data": entry}


@router.delete("/knowledge/{entry_id}", status_code=204)
def delete_knowledge(entry_id: int, admin: EditorAdmin, db: DbSession) -> Response:
    db.delete(get_owned(db, KnowledgeEntry, entry_id, admin.institute_id, "Knowledge entry"))
    db.commit()
    return Response(status_code=204)


def _session_out(row: ChatSession, count: int) -> dict:
    return {"id": row.id, "session_id": row.session_identifier, "created_at": row.created_at,
            "updated_at": row.updated_at, "message_count": count}


@router.get("/chat-sessions", response_model=Page[SessionOut])
def list_sessions(admin: CurrentAdmin, db: DbSession, limit: int = Query(50, ge=1, le=200),
                  offset: int = Query(0, ge=0)):
    where = ChatSession.institute_id == admin.institute_id
    total = db.scalar(select(func.count()).select_from(ChatSession).where(where)) or 0
    rows = db.execute(select(ChatSession, func.count(ChatMessage.id))
                      .outerjoin(ChatMessage, ChatMessage.session_id == ChatSession.id)
                      .where(where).group_by(ChatSession.id)
                      .order_by(ChatSession.updated_at.desc(), ChatSession.id.desc())
                      .limit(limit).offset(offset)).all()
    return {"data": [_session_out(s, n) for s, n in rows],
            "meta": PageMeta(total=total, limit=limit, offset=offset)}


@router.get("/chat-sessions/{session_pk}", response_model=Envelope[SessionDetail])
def read_session(session_pk: int, admin: CurrentAdmin, db: DbSession):
    row = get_owned(db, ChatSession, session_pk, admin.institute_id, "Chat session")
    messages = [MessageOut.model_validate(m) for m in row.messages]
    return {"data": {**_session_out(row, len(messages)), "messages": messages}}


@router.get("/stats", response_model=Envelope[Stats])
def stats(admin: CurrentAdmin, db: DbSession):
    mine = ChatMessage.institute_id == admin.institute_id

    def count(*where) -> int:
        return db.scalar(select(func.count()).select_from(ChatMessage).where(mine, *where)) or 0

    categories = db.execute(select(ChatMessage.matched_category, func.count()).where(mine)
                            .group_by(ChatMessage.matched_category)).all()
    unanswered = db.scalars(select(ChatMessage.student_message)
                            .where(mine, ChatMessage.matched_category == "fallback")
                            .order_by(ChatMessage.id.desc()).limit(20)).all()
    average = db.scalar(select(func.avg(ChatMessage.confidence)).where(mine))
    return {"data": Stats(
        total_sessions=db.scalar(select(func.count()).select_from(ChatSession)
                                 .where(ChatSession.institute_id == admin.institute_id)) or 0,
        total_messages=count(),
        messages_last_7_days=count(ChatMessage.created_at >= utcnow() - timedelta(days=7)),
        fallback_count=count(ChatMessage.matched_category == "fallback"),
        human_support_count=count(ChatMessage.requires_human_support),
        average_confidence=round(float(average or 0), 3),
        by_category={c or "other": n for c, n in categories},
        recent_unanswered=list(unanswered),
    )}
