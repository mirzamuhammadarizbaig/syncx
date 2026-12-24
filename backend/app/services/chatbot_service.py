"""Rule-based chatbot engine.

Pipeline: normalise -> find courses -> detect intents -> answer from structured
tables, else from FAQs/knowledge, else a polite fallback. Every fact in a reply
comes from the institute's own rows; the engine never composes values itself.
"""
from __future__ import annotations

import re
import secrets
from dataclasses import dataclass, field
from datetime import date, datetime
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database.base import utcnow
from app.models import ChatMessage, ChatSession, Course
from app.services.knowledge_service import Catalogue, get_institute_by_slug, load_catalogue
from app.services.responses import label, t
from app.services.retrieval_service import (AMBIGUITY_MARGIN, FAQ_THRESHOLD, FAQIndex, search_knowledge)
from app.utils.text import detect_language, tokenize

MAX_LISTED = 3
DAYS = {"monday": "Mon", "tuesday": "Tue", "wednesday": "Wed", "thursday": "Thu", "friday": "Fri"}
STREAMS = {"science", "general", "premedical", "preengineering", "compsci", "commerce"}
STREAM_ALIASES = {"computerscience": "compsci"}
# Topics answered by FAQs/policies, never by the course tables.
POLICY = {"discount", "scholarship", "sibling", "refund", "late", "guarantee", "afford", "document", "teacher", "holiday", "girl"}
# Words that carry no topic of their own.
NEUTRAL = {"class", "course", "batch", "offer", "when", "ref", "howmuch", "monthly", "total", "when_date",
           "new", "next", "current", "daily", "year", "study", "join", "student", "students", "child", "son",
           "daughter", "structure", "bacha", "bache", "parhna", "padhna", "hours", "detail", "details", "info", "information"}
INTENT_WORDS = {"fee", "timing", "timetable", "start", "duration", "eligibility", "syllabus", "certificate",
                "weekend", "seat", "open", "office", "where", "address", "contact", "phone", "email",
                "whatsapp", "website"}
CATEGORY = {"fee": "fees", "timing": "schedule", "timetable": "schedule", "start": "schedule",
            "duration": "duration", "eligibility": "eligibility", "syllabus": "syllabus",
            "certificate": "certificates", "weekend": "schedule", "seat": "admission", "info": "courses"}


@dataclass
class Reply:
    answer: str
    confidence: float
    category: str | None = None
    source_type: str | None = None
    source_reference: str | None = None
    source_page: int | None = None
    requires_human: bool = False
    needs_clarification: bool = False
    suggestions: list[str] = field(default_factory=list)
    context: dict | None = None  # None keeps the previous session context


@dataclass
class Question:
    tokens: list[str]
    language: str
    courses: list[Course]
    grades: set[int]
    streams: set[str]
    leftover: set[str]  # topic words not explained by a course or an intent


def money(course: Course, value: int) -> str:
    return f"{course.currency} {value:,}"


def fmt_date(value: date) -> str:
    return f"{value.day} {value.strftime('%B %Y')}"


class ChatbotEngine:
    def __init__(self, catalogue: Catalogue, today: date) -> None:
        self.cat = catalogue
        self.today = today

    # ---------------------------------------------------------------- analysis
    def analyse(self, message: str, context: dict) -> Question:
        tokens = tokenize(message, self.cat.vocabulary)
        used: set[int] = set()

        explicit: list[Course] = []
        for alias, course in self.cat.aliases:
            size = len(alias)
            for start in range(len(tokens) - size + 1):
                span = set(range(start, start + size))
                if tokens[start:start + size] != alias:
                    continue
                if not span & used or any(tokens[start:start + size] == a and c in explicit
                                          for a, c in self.cat.aliases):
                    used |= span
                    if course not in explicit:
                        explicit.append(course)

        grades: set[int] = set()
        streams: set[str] = set()
        pending = bool(context.get("pending"))
        for i, token in enumerate(tokens):
            if i in used:
                continue
            found: set[int] = set()
            if token.isdigit() and 1 <= int(token) <= 12:
                near_class = "class" in tokens[max(0, i - 1):i + 2]
                if near_class or (int(token) >= 6 and (pending or "fee" in tokens or len(tokens) == 1)):
                    found = {int(token)}
            elif token in ("year1", "year2"):
                found = {11} if token == "year1" else {12}
            elif token == "matric":
                found = {9, 10}
            elif token in ("inter", "ics"):
                found = {11, 12}
            if token == "ics":
                streams.add("compsci")
            if found:
                grades |= found
                used.add(i)
            if token in STREAMS:
                streams.add(token)
                used.add(i)
        # "11th"/"12th" narrow a broader word such as "inter".
        exact = {int(x) for x in tokens if x in ("11", "12")} | ({11} if "year1" in tokens else set()) | (
            {12} if "year2" in tokens else set())
        if exact and grades & exact:
            grades &= exact

        courses = explicit
        if not courses and (grades or streams):
            courses = [c for c in self.cat.courses if c.facets.get("grade")
                       and (not grades or c.facets["grade"] in grades)
                       and (not streams or self._stream_matches(c, streams))]
        elif not courses:
            for i, token in enumerate(tokens):
                if token in self.cat.name_words:
                    used.add(i)
                    courses += [c for c in self.cat.name_words[token] if c not in courses]

        leftover = {tok for i, tok in enumerate(tokens)
                    if i not in used and tok not in NEUTRAL and tok not in INTENT_WORDS}
        return Question(tokens, detect_language(message), courses, grades, streams, leftover)

    @staticmethod
    def _stream_matches(course: Course, streams: set[str]) -> bool:
        stream = STREAM_ALIASES.get(course.facets.get("stream", ""), course.facets.get("stream"))
        if stream in streams:
            return True
        grade = course.facets.get("grade", 0)
        return "science" in streams and grade >= 11 and stream in {"premedical", "preengineering", "compsci"}

    def intents(self, q: Question, raw: str) -> list[str]:
        words = set(q.tokens)
        found: list[str] = []
        if words & {"fee"} or ("howmuch" in words and q.courses and not words & {"duration", "seat"}):
            found.append("fee")
        if "seat" in words:
            found.append("seat")
        if "timetable" in words or (q.courses and any(d in raw.lower() for d in DAYS)):
            found.append("timetable")
        elif words & {"timing", "open"} or ("batch" in words and not words & {"start", "when", "new", "next"}
                                            and "weekend" not in words):
            found.append("timing")
        if "weekend" in words:
            found.append("weekend")
        if "duration" in words:
            found.append("duration")
        if "eligibility" in words:
            found.append("eligibility")
        if "syllabus" in words:
            found.append("syllabus")
        if "certificate" in words and q.courses:
            found.append("certificate")
        if "start" in words or ("when" in words and words & {"batch", "class", "course"}) or (
                words & {"new", "next"} and "batch" in words):
            found.append("start")
        return found

    # ---------------------------------------------------------------- replies
    def contact_text(self) -> str:
        inst = self.cat.institute
        parts = [inst.phone]
        if office := inst.contacts.get("admission_office"):
            parts.append(f"admission office {office}")
        parts.append(inst.email)
        return ", ".join(p for p in parts if p)

    def notice(self) -> str:
        text = self.cat.institute.contacts.get("answer_notice", "")
        return f"\n({text})" if text else ""

    def fallback(self, lang: str) -> Reply:
        contact = self.contact_text()
        answer = t("fallback", lang)
        if contact:
            answer += "\n" + t("contact_line", lang, contact=contact)
        return Reply(answer, 0.0, "fallback", requires_human=True)

    def respond(self, message: str, context: dict) -> Reply:
        lang = detect_language(message)
        plain = re.sub(r"[^\w\s\u0600-\u06FF]", " ", message.lower()).split()
        name = self.cat.institute.name
        if plain and len(plain) <= 4:
            if set(plain) <= {"hi", "hello", "hey", "salam", "assalam", "o", "u", "alaikum", "aoa", "asalam",
                              "walaikum", "sir", "there", "السلام", "علیکم", "سلام"}:
                return Reply(t("greeting", lang, name=name), 1.0, "greeting")
            if set(plain) & {"thanks", "thank", "shukriya", "shukria", "jazakallah", "شکریہ"}:
                return Reply(t("thanks", lang, name=name), 1.0, "greeting")

        q = self.analyse(message, context)
        intents = self.intents(q, message)

        # A short answer to our own "which one?" question.
        pending = context.get("pending")
        # A tapped suggestion is a course's exact name, so it needs no interpreting.
        tapped = [c for c in self.cat.courses if pending and c.code in pending["codes"]
                  and c.name.casefold() == message.strip().casefold()]
        if tapped:
            q.courses, q.leftover, intents = tapped, set(), pending["intents"]
        elif pending and not intents and not q.leftover:
            narrowed = [c for c in q.courses if c.code in pending["codes"]] or q.courses
            if narrowed:
                q.courses, intents = narrowed, pending["intents"]
        # Follow-ups such as "iski duration?" or "and timing?" refer to the last course.
        elif not q.courses and context.get("codes") and intents and not q.leftover:
            first = message.lower().split()[0] if message.split() else ""
            if "ref" in q.tokens or first in {"and", "aur", "اور"} or len(q.tokens) == 1:
                q.courses = [c for c in self.cat.courses if c.code in context["codes"]]

        words = set(q.tokens)
        if q.grades and not q.courses:
            offered = sorted({c.facets["grade"] for c in self.cat.courses if c.facets.get("grade")})
            if offered and not q.grades & set(offered):
                return Reply(t("no_grade", q.language, grade=", ".join(map(str, sorted(q.grades))),
                               grades=", ".join(map(str, offered))), 0.9, "courses", "course", "Course catalogue")

        if q.courses and q.leftover and not words & POLICY:
            teaching = [c for c in q.courses if q.leftover <= self.subject_words(c)]
            if teaching:
                q.courses, q.leftover = teaching, set()
                intents = intents or ["syllabus"]

        if words & POLICY or (q.leftover and not (q.courses and intents)):
            reply = self.from_library(q)
            if reply:
                return reply
            return self.fallback(q.language)

        if q.courses and (intents or not q.leftover):
            return self.course_reply(q, intents or ["info"])

        reply = self.general_reply(q, intents)
        if reply:
            return reply
        return self.from_library(q) or self.fallback(q.language)

    def subject_words(self, course: Course) -> set[str]:
        return set(tokenize(" ".join(course.subjects), self.cat.vocabulary))

    def from_library(self, q: Question) -> Reply | None:
        # Course-fee FAQs are skipped: live course rows are the source of truth for money.
        faqs = [f for f in self.cat.faqs if f.category != "course_fee"]
        tokens = q.tokens
        if q.courses and set(tokens) & POLICY:
            names = {t_ for alias, course in self.cat.aliases if course in q.courses for t_ in alias}
            tokens = [x for x in tokens if x not in names and x != "course"]
        matches = FAQIndex(faqs, self.cat.vocabulary).search(tokens)
        # A word the institute's content never mentions (another language, sport, subject...)
        # needs a much closer match, so we do not answer about something else.
        unknown = {w for w in q.leftover - self.cat.corpus if not w.isdigit()}
        threshold = 0.8 if unknown else FAQ_THRESHOLD
        if matches and matches[0].score >= threshold:
            top = matches[0]
            close = [m for m in matches[1:3] if top.score - m.score <= AMBIGUITY_MARGIN]
            if close and top.score < 0.7:
                options = [m.item.question for m in [top, *close]]
                return Reply(t("did_you_mean", q.language) + "\n" + "\n".join(f"- {o}" for o in options),
                             top.score, "clarification", needs_clarification=True, suggestions=options)
            faq = top.item
            return Reply(faq.answer, top.score, faq.category, "faq",
                         faq.source_reference or faq.question, faq.source_page)
        if unknown:
            return None
        hit = search_knowledge(self.cat.knowledge, q.tokens, self.cat.vocabulary)
        if hit:
            entry = hit.item
            content = entry.content
            if len(content) > 700:
                content = content[:700].rsplit("\n", 1)[0] + "\n..."
            return Reply(f"{entry.title}\n{content}", hit.score, entry.category, "knowledge",
                         entry.title, entry.source_page)
        return None

    def general_reply(self, q: Question, intents: list[str]) -> Reply | None:
        """Questions that do not name a course."""
        inst, lang, words = self.cat.institute, q.language, set(q.tokens)
        courses = self.cat.courses
        if words & {"contact", "phone", "email", "whatsapp", "website"}:
            lines = [f"Phone: {inst.phone}", f"Email: {inst.email}", f"Website: {inst.website}"]
            lines += [f"{k.replace('_', ' ').capitalize()}: {v}" for k, v in inst.contacts.items()
                      if k != "answer_notice"]
            return Reply("\n".join(x for x in lines if not x.endswith(": ")) + self.notice(), 0.95, "contact",
                         "institute", "Contact details")
        if words & {"where", "address"} and not intents and inst.address:
            return Reply(t("address", lang, name=inst.name, address=inst.address) + self.notice(), 0.95,
                         "location", "institute", "Address")
        office_question = "office" in words or ("open" in words and "weekend" in words)
        if office_question and inst.operating_hours:
            return Reply(t("office", lang, hours=inst.operating_hours), 0.95, "contact", "institute", "Office hours")
        if "admission" in words:
            return None  # admission steps and dates live in the FAQs
        if "fee" in intents or "howmuch" in words:
            return self.ask_course(q, ["fee"], courses)
        if "weekend" in intents:
            names = [c.name for c in courses if any(self._is_weekend(b.days) for b in self.running(c))]
            if names:
                return Reply(t("weekend_list", lang, courses=", ".join(names)), 0.9, "schedule", "batch",
                             "Batch schedules")
            return None
        if "seat" in intents:
            return Reply(t("seat", lang) + "\n" + t("contact_line", lang, contact=self.contact_text()), 0.9,
                         "admission", requires_human=True)
        parts: list[str] = []
        if "start" in intents:
            parts.append(self.intake_overview(lang))
        if "timing" in intents or "start" in intents:
            parts.append(self.timing_overview(lang))
            if "timing" in intents and inst.operating_hours:
                parts.append(t("office", lang, hours=inst.operating_hours))
            if not courses:
                return None
            return Reply("\n\n".join(parts), 0.9, "schedule", "batch", "Batch schedules")
        if intents:
            return self.ask_course(q, intents, courses)
        if words & {"course", "offer"} and courses:
            lines = [t("courses", lang)]
            for group in dict.fromkeys(c.group_name for c in courses):
                names = ", ".join(c.name for c in courses if c.group_name == group)
                lines.append(f"- {group or 'Courses'}: {names}")
            return Reply("\n".join(lines), 0.95, "courses", "course", "Course catalogue")
        return None

    def ask_course(self, q: Question, intents: list[str], candidates: list[Course]) -> Reply:
        names = [c.name for c in candidates]
        groups = list(dict.fromkeys(c.group_name for c in candidates if c.group_name))
        options = ", ".join(groups if len(names) > 8 and groups else names)
        return Reply(t("which_course", q.language, options=options), 0.5, CATEGORY.get(intents[0]),
                     needs_clarification=True, suggestions=names[:6],
                     context={"pending": {"intents": intents, "codes": [c.code for c in candidates]}})

    def course_reply(self, q: Question, intents: list[str]) -> Reply:
        courses, lang = q.courses, q.language
        codes = [c.code for c in courses]
        if len(courses) > MAX_LISTED:
            if set(intents) <= {"timing", "start", "duration"}:
                grouped = self.shared_answer(q, intents)
                if grouped:
                    return grouped
            return self.ask_course(q, intents, courses)
        blocks = ["\n".join(self.describe(course, intent, lang) for intent in intents) for course in courses]
        answer = "\n\n".join(blocks)
        if "fee" in intents:
            answer += self.notice()
        several = len(courses) > 1
        context: dict = {"codes": codes}
        if several:
            answer += "\n\n" + t("which_one", lang)
            context["pending"] = {"intents": intents, "codes": codes}
        unpublished = "fee" in intents and any(c.fee_monthly is None for c in courses)
        first = courses[0]
        return Reply(answer, 0.0 if unpublished else (0.75 if several else 0.95),
                     CATEGORY[intents[0]], "course",
                     "; ".join(c.source_reference or c.code for c in courses), first.source_page,
                     requires_human=unpublished or "seat" in intents, needs_clarification=several,
                     suggestions=[c.name for c in courses] if several else [], context=context)

    def shared_answer(self, q: Question, intents: list[str]) -> Reply | None:
        values: dict[str, list[str]] = {}
        for course in q.courses:
            parts = [self.describe(course, i, q.language).removeprefix(f"{course.name} ({course.code}). ")
                     for i in intents]
            values.setdefault("\n".join(parts), []).append(course.name)
        if len(values) > MAX_LISTED:
            return None
        answer = "\n\n".join(f"{', '.join(names)}:\n{value}" for value, names in values.items())
        return Reply(answer, 0.85, CATEGORY[intents[0]], "course", "Course catalogue",
                     context={"codes": [c.code for c in q.courses]})

    @staticmethod
    def _is_weekend(days: str) -> bool:
        return set(re.findall(r"Sat|Sun", days)) == {"Sat", "Sun"}

    def next_intake(self, course: Course) -> date | None:
        upcoming = sorted(d for d in map(date.fromisoformat, course.intake_dates) if d >= self.today)
        return upcoming[0] if upcoming else None

    @staticmethod
    def running(course: Course) -> list:
        return [b for b in course.batches if b.status != "cancelled"]

    def batch_text(self, batches: list) -> str:
        return "; ".join(f"{b.name} {b.days} {b.start_time:%H:%M}-{b.end_time:%H:%M}"
                         + (" (full)" if b.status == "full" else "") for b in batches)

    def describe(self, c: Course, intent: str, lang: str) -> str:
        head = f"{c.name} ({c.code})"
        unknown = t("fallback", lang)
        if intent == "fee":
            if c.fee_monthly is None:
                return f"{head}: {unknown} {t('contact_line', lang, contact=self.contact_text())}"
            text = f"{head}: {money(c, c.fee_monthly)} {label('per_month', lang, months=c.duration_months or '?')}."
            once = [f"{label(k, lang)} {money(c, v)}" for k in ("admission", "registration", "materials", "exam", "lab")
                    if (v := getattr(c, f"fee_{k}")) is not None]
            if once:
                text += f"\n{label('once', lang)}: {', '.join(once)}."
            for key, value in (("deposit", c.fee_deposit), ("total", c.total_estimated_cost),
                               ("joining", c.due_at_joining)):
                if value is not None:
                    text += f"\n{label(key, lang)}: {money(c, value)}."
            return text
        if intent == "seat":
            return f"{head}: {t('seat', lang)}"
        if intent == "duration":
            return f"{head}. {label('duration', lang)}: {c.duration or unknown}"
        if intent == "eligibility":
            return f"{head}. {label('eligibility', lang)}: {c.eligibility or unknown}"
        if intent == "syllabus":
            return f"{head}. {label('subjects', lang)}: {', '.join(c.subjects) or unknown}"
        if intent == "certificate":
            return f"{head}. {label('certificate', lang)}: {c.certificate or unknown}"
        if intent == "timetable" and c.weekly_timetable:
            days = [f"{day}: {', '.join(subjects)}" for day, subjects in c.weekly_timetable.items()]
            return f"{head}\n" + "\n".join(days)
        if intent in ("timing", "timetable"):
            return f"{head}. {label('batches', lang)}: {self.batch_text(self.running(c)) or unknown}"
        if intent == "weekend":
            weekend = [b for b in self.running(c) if self._is_weekend(b.days)]
            if weekend:
                return f"{head}: {self.batch_text(weekend)}"
            return t("no_weekend", lang, name=head, batches=self.batch_text(self.running(c)) or "-")
        if intent == "start":
            upcoming = self.next_intake(c)
            return f"{head}. {label('next_intake', lang)}: " + (
                fmt_date(upcoming) if upcoming else label("no_intake", lang))
        lines = [head, f"{label('duration', lang)}: {c.duration}", f"{label('eligibility', lang)}: {c.eligibility}",
                 f"{label('subjects', lang)}: {', '.join(c.subjects)}"]
        if c.fee_monthly is not None:
            lines.append(f"{money(c, c.fee_monthly)} {label('per_month', lang, months=c.duration_months or '?')}")
        if self.running(c):
            lines.append(f"{label('batches', lang)}: {self.batch_text(self.running(c))}")
        return "\n".join(line for line in lines if not line.endswith(": "))

    def timing_overview(self, lang: str) -> str:
        lines = [t("timings", lang)]
        for group in dict.fromkeys(c.group_name for c in self.cat.courses):
            slots = dict.fromkeys(f"{b.name} {b.start_time:%H:%M}-{b.end_time:%H:%M}"
                                  for c in self.cat.courses if c.group_name == group for b in self.running(c))
            if slots:
                lines.append(f"- {group or 'Courses'}: {', '.join(slots)}")
        return "\n".join(lines)

    def intake_overview(self, lang: str) -> str:
        lines = [t("intakes", lang)]
        for group in dict.fromkeys(c.group_name for c in self.cat.courses):
            dates = sorted({d for c in self.cat.courses if c.group_name == group if (d := self.next_intake(c))})
            text = ", ".join(fmt_date(d) for d in dates) or label("no_intake", lang)
            lines.append(f"- {group or 'Courses'}: {text}")
        return "\n".join(lines)


# -------------------------------------------------------------------- service
_SENSITIVE = [
    (re.compile(r"\b\d{5}-?\d{7}-?\d\b"), "[id number removed]"),
    (re.compile(r"\b(?:\d[ -]?){12,18}\d\b"), "[card number removed]"),
    (re.compile(r"(?i)\b(password|pin)\b\s*(is|:|=)?\s*\S+"), r"\1 [removed]"),
]


def redact(text: str) -> str:
    for pattern, replacement in _SENSITIVE:
        text = pattern.sub(replacement, text)
    return text


def current_date() -> date:
    return datetime.now(ZoneInfo(get_settings().timezone)).date()


def handle_message(db: Session, slug: str, session_identifier: str | None, message: str,
                   today: date | None = None) -> tuple[ChatSession, Reply]:
    """Answer one message and record it, in a single transaction."""
    institute = get_institute_by_slug(db, slug)
    session = None
    if session_identifier:
        # Filtering by institute means another institute's session id is simply "unknown".
        session = db.scalar(select(ChatSession).where(ChatSession.session_identifier == session_identifier,
                                                      ChatSession.institute_id == institute.id))
    if session is None:
        session = ChatSession(institute_id=institute.id, session_identifier=secrets.token_urlsafe(24), context={})
        db.add(session)
        db.flush()

    engine = ChatbotEngine(load_catalogue(db, institute), today or current_date())
    reply = engine.respond(message, dict(session.context or {}))

    if reply.context is not None:
        session.context = reply.context
    elif session.context.get("pending"):
        session.context = {k: v for k, v in session.context.items() if k != "pending"}
    session.updated_at = utcnow()
    db.add(ChatMessage(institute_id=institute.id, session_id=session.id, student_message=redact(message),
                       bot_response=reply.answer, matched_category=reply.category, source_type=reply.source_type,
                       source_reference=(reply.source_reference or "")[:300] or None,
                       confidence=reply.confidence, requires_human_support=reply.requires_human))
    db.commit()
    return session, reply
