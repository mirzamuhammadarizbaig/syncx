"""Loads one institute's data. Every query here is filtered by institute_id."""
from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.errors import not_found
from app.models import FAQ, Course, Institute, KnowledgeEntry
from app.utils.text import LEXICON, tokenize

_GENERIC_NAME_WORDS = {"course", "class", "year1", "year2", "group", "preparation", "language", "and", "first",
                       "second", "basic", "office", "development", "fundamentals", "foundation"}


def get_institute_by_slug(db: Session, slug: str) -> Institute:
    institute = db.scalar(select(Institute).where(Institute.slug == slug, Institute.is_active))
    if institute is None:
        raise not_found("Institute")
    return institute


@dataclass
class Catalogue:
    institute: Institute
    courses: list[Course]
    faqs: list[FAQ]
    knowledge: list[KnowledgeEntry]
    vocabulary: set[str]
    aliases: list[tuple[list[str], Course]]        # longest first
    name_words: dict[str, list[Course]]
    corpus: set[str]                               # every topic word this institute's content uses


def load_catalogue(db: Session, institute: Institute) -> Catalogue:
    courses = list(db.scalars(select(Course).options(selectinload(Course.batches))
                              .where(Course.institute_id == institute.id, Course.is_available)
                              .order_by(Course.id)))
    faqs = list(db.scalars(select(FAQ).where(FAQ.institute_id == institute.id, FAQ.is_active, FAQ.is_public)
                           .order_by(FAQ.id)))
    knowledge = list(db.scalars(select(KnowledgeEntry).where(KnowledgeEntry.institute_id == institute.id)
                                .order_by(KnowledgeEntry.id)))

    texts = [c.name for c in courses] + [a for c in courses for a in c.aliases]
    texts += [t for f in faqs for t in [f.question, *f.alternatives, *f.keywords]]
    vocabulary = {w.strip("().,?!").lower() for text in texts for w in text.split()}
    vocabulary = {w for w in vocabulary if len(w) >= 4 and w.isascii() and w.isalpha() and w not in LEXICON}

    aliases: list[tuple[list[str], Course]] = []
    name_words: dict[str, list[Course]] = {}
    for course in courses:
        for text in [course.name, course.code, *course.aliases]:
            tokens = tokenize(text, vocabulary)
            # A name made only of facet words ("Grade 9 Science Group") is handled by facets instead.
            if tokens and not (course.facets and text == course.name):
                aliases.append((tokens, course))
        if not course.facets.get("grade"):
            for token in set(tokenize(course.name, vocabulary)) - _GENERIC_NAME_WORDS:
                name_words.setdefault(token, []).append(course)
    aliases.sort(key=lambda pair: -len(pair[0]))
    texts += [f.answer for f in faqs] + [f"{k.title} {k.content}" for k in knowledge]
    texts += [" ".join(c.subjects) for c in courses]
    corpus = {token for text in texts for token in tokenize(text)}
    return Catalogue(institute, courses, faqs, knowledge, vocabulary, aliases, name_words, corpus)
