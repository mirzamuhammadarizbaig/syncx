"""Extract the SYNCX handbook PDF into data/institutes/syncx.json.

This parser is specific to the layout of this handbook. Other institutes only need
a JSON file with the same shape; the import script and chatbot engine are generic.

    python -m scripts.extract_pdf            (needs: pip install pdfplumber)
"""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime
from pathlib import Path

import pdfplumber

from scripts.curation import COURSE_META, EXTRA_FAQS, FAQ_ALIASES, KB_SECTIONS

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "data/institutes/syncx_handbook.pdf"
OUT = ROOT / "data/institutes/syncx.json"
DOC = "SYNCX_Coaching_Centre_Handbook.pdf"

FOOTER = re.compile(r"^(SYNCX COACHING CENTRE Learn Today.*|Fictional demonstration data \|.*Page \d+)$")


def clean_lines(text: str) -> list[str]:
    return [ln.strip() for ln in text.splitlines() if ln.strip() and not FOOTER.match(ln.strip())]


def money(value: str) -> int:
    match = re.search(r"PKR\s+([\d,]+)", value)
    return int(match.group(1).replace(",", "")) if match else 0


def parse_date(text: str) -> str:
    return datetime.strptime(text, "%d %B %Y").date().isoformat()


def parse_intakes(duration_cell: str) -> list[str]:
    tail = duration_cell.split("next intake:", 1)[1].strip()
    if " to " in tail:  # session range: only the first date is an intake
        return [parse_date(tail.split(" to ")[0].strip())]
    full = re.findall(r"\d{1,2} [A-Z][a-z]+ \d{4}", tail)
    if len(full) >= 1 and not re.search(r"\b\d{1,2} [A-Z][a-z]{2},", tail):
        return [parse_date(d) for d in full]
    year = re.findall(r"\d{4}", tail)[-1]
    short = re.findall(r"(\d{1,2}) ([A-Z][a-z]{2})\b", tail)
    return [datetime.strptime(f"{d} {m} {year}", "%d %b %Y").date().isoformat() for d, m in short]


def parse_course(page, number: int) -> dict:
    tables = page.extract_tables()
    info = {row[0].replace("\n", " "): row[1].replace("\n", " ") for row in tables[0][1:]}
    syllabus_table = next(t for t in tables if t[0][0] == "Subject or module")
    fee_table = next(t for t in tables if t[0][0] == "Fee head")
    name, code = re.match(r"^(.*) \(([A-Z]{3}-[A-Z0-9]+)\)$", tables[0][0][1].replace("\n", " ")).groups()
    fees = {row[0].replace("\n", " "): row[1] for row in fee_table[1:]}
    total = next(money(v) for k, v in fees.items() if "total estimated" in k)
    text = "\n".join(clean_lines(page.extract_text()))
    outcomes = text.split(f"{code} learning outcomes", 1)[1].replace("\n", " ").strip()
    batches = re.findall(r"(SCH-[MA]|INT-[MAE]|TST-[EW]|SC-[MEW]|CR-[AW]) (\d\d:\d\d)–(\d\d:\d\d)",
                         info["Available batches"])
    meta = COURSE_META[code]
    return {
        "code": code,
        "name": name,
        "group_name": info["Programme group"],
        "description": outcomes,
        "eligibility": info["Eligibility"],
        "duration": info["Duration"].split(";")[0],
        "duration_months": int(info["Duration"].split()[0]),
        "intake_dates": parse_intakes(info["Duration"]),
        "subjects": [s.strip() for s in info["Subjects covered"].split(",")],
        "syllabus": {r[0].replace("\n", " "): r[1].replace("\n", " ") for r in syllabus_table[1:]},
        "certificate": info["Certificate"],
        "fee_monthly": money(fees["Monthly tuition"]),
        "fee_admission": money(fees["Admission fee"]),
        "fee_registration": money(fees["Registration fee"]),
        "fee_materials": money(fees["Study materials fee"]),
        "fee_exam": money(fees["Examination fee"]),
        "fee_lab": money(fees["Laboratory fee"]),
        "fee_deposit": money(fees["Security deposit (refundable)"]),
        "total_estimated_cost": total,
        "due_at_joining": money(fees["Due at joining"]),
        "facets": meta["facets"],
        "aliases": meta["aliases"],
        "batches": [batch_for(code, b, s, e) for b, s, e in batches],
        "source_reference": f"Section 3, {code}",
        "source_page": number,
    }


def batch_for(course: str, batch: str, start: str, end: str) -> dict:
    if batch.startswith(("SCH", "INT")):
        days = "Mon-Fri"
    elif batch == "TST-E":
        days = "Mon, Wed, Fri"
    elif batch in {"TST-W", "SC-W", "CR-W"}:
        days = "Sat, Sun"
    elif batch == "CR-A":
        days = "Mon-Thu"
    else:  # SC-M / SC-E: days depend on the course (page 39)
        days = "Tue, Thu, Sat" if course in {"LNG-SPK", "CMP-OFF", "CMP-WEB"} else "Mon, Wed, Fri"
    return {"name": batch, "days": days, "start_time": start, "end_time": end}


def parse_faqs(pdf) -> list[dict]:
    faqs: list[dict] = []
    for number in (47, 48, 49, 50):
        current: dict | None = None
        for line in clean_lines(pdf.pages[number - 1].extract_text()):
            if line.startswith("15. Contact"):
                break
            match = re.match(r"^FAQ (\d+)\. (.+)$", line)
            if match:
                current = {"n": int(match.group(1)), "question": match.group(2), "answer": "", "page": number}
                faqs.append(current)
            elif current and not re.match(r"^14\. ", line):
                current["answer"] = f"{current['answer']} {line}".strip()
    result = []
    for faq in faqs:
        meta = FAQ_ALIASES.get(faq["n"], {})
        result.append({
            "external_key": f"faq-{faq['n']}",
            "question": faq["question"],
            "answer": faq["answer"],
            "category": meta.get("category", "general"),
            "keywords": meta.get("keywords", []),
            "alternatives": meta.get("alternatives", []),
            "course_code": meta.get("course"),
            "source_reference": f"Section 14, FAQ {faq['n']}",
            "source_page": faq["page"],
        })
    return result


def parse_knowledge(pdf) -> list[dict]:
    lines: list[tuple[int, str]] = []
    for number in range(1, len(pdf.pages) + 1):
        lines += [(number, ln) for ln in clean_lines(pdf.pages[number - 1].extract_text())]
    entries = []
    for key, title, category, page, start, end in KB_SECTIONS:
        begin = next(i for i, (p, ln) in enumerate(lines) if p >= page and ln.startswith(start))
        stop = next(i for i, (p, ln) in enumerate(lines) if i > begin and ln.startswith(end))
        entries.append({
            "external_key": key,
            "title": title,
            "category": category,
            "content": "\n".join(ln for _, ln in lines[begin + 1:stop]),
            "source_document": DOC,
            "source_page": lines[begin][0],
        })
    return entries


def parse_timetables(pdf, courses: list[dict]) -> None:
    """Weekly subject timetables (pages 36-38), in the order their headings appear."""
    groups = [["SCH-06", "SCH-07", "SCH-08"], ["SCH-09S"], ["SCH-09G"], ["SCH-10S"], ["SCH-10G"], ["INT-11PM"],
              ["INT-11PE"], ["INT-11CS"], ["INT-12PM"], ["INT-12PE"], ["INT-12CS"], ["COM-11"], ["COM-12"]]
    tables = [(n, t) for n in (36, 37, 38) for t in pdf.pages[n - 1].extract_tables() if t[0][0] == "Day"]
    if len(tables) != len(groups):
        raise ValueError(f"expected {len(groups)} timetables, found {len(tables)}")
    by_code = {c["code"]: c for c in courses}
    for codes, (page, table) in zip(groups, tables):
        for code in codes:
            by_code[code]["weekly_timetable"] = {
                row[0]: [cell.replace("\n", " ") for cell in row[1:]] for row in table[1:]}


def verify(courses: list[dict], pdf) -> list[str]:
    """Cross-check course pages against the arithmetic and the two summary tables."""
    problems = []
    summary = "\n".join(pdf.pages[32].extract_text().splitlines())
    structured = pdf.pages[53].extract_text()
    for c in courses:
        once = sum(c[f"fee_{k}"] for k in ("admission", "registration", "materials", "exam", "lab"))
        total = c["fee_monthly"] * c["duration_months"] + once
        if total != c["total_estimated_cost"]:
            problems.append(f"{c['code']}: total {c['total_estimated_cost']} != computed {total}")
        joining = c["fee_monthly"] + once - c["fee_exam"] + c["fee_deposit"]
        if joining != c["due_at_joining"]:
            problems.append(f"{c['code']}: due at joining {c['due_at_joining']} != computed {joining}")
        cell = lambda v: f"{v:,}" if v else "-"  # noqa: E731
        row = " ".join([c["code"], cell(c["fee_monthly"]), str(c["duration_months"]),
                        *(cell(c[f"fee_{k}"]) for k in ("admission", "registration", "deposit",
                                                        "materials", "exam", "lab")),
                        cell(c["total_estimated_cost"])])
        if row not in summary:
            problems.append(f"{c['code']}: Section 4 fee table differs from course page")
        row = (f"{c['code']} PKR {c['fee_monthly']:,} PKR {once:,} PKR {c['fee_deposit']:,} "
               f"PKR {c['total_estimated_cost']:,}")
        if row not in structured:
            problems.append(f"{c['code']}: Section 16A fee table differs from course page")
    return problems


def main() -> int:
    with pdfplumber.open(PDF) as pdf:
        courses = [parse_course(pdf.pages[n - 1], n) for n in range(7, 33)]
        parse_timetables(pdf, courses)
        faqs = parse_faqs(pdf)
        for faq in EXTRA_FAQS:
            faqs.append({"course_code": None, **faq})
        knowledge = parse_knowledge(pdf)
        problems = verify(courses, pdf)
    data = {
        "institute": {
            "name": "SYNCX Coaching Centre",
            "slug": "demo-coaching",
            "description": "Private Coaching & Academic Development Centre for Grade 6 to Grade 12, entry test "
                           "preparation and skill courses. Established 2018. Demonstration data: the institute, "
                           "people, fees and contacts are fictional.",
            "address": "Plot D-00, Demo Street, Block 13, Gulshan-e-Iqbal, Karachi",
            "phone": "+92 300 0000001",
            "email": "info@syncxcoaching.example",
            "website": "https://www.syncxcoaching.vercel.app",
            "operating_hours": "Monday-Saturday, 08:00-21:00 (admissions 10:00-18:00). Sunday office closed.",
            "contacts": {
                "answer_notice": "Demonstration data: fees and contacts are fictional.",
                "whatsapp": "+92 300 0000002",
                "admission_office": "+92 300 0000003",
                "admissions_email": "admissions@syncxcoaching.example",
                "accounts_email": "accounts@syncxcoaching.example",
            },
        },
        "courses": courses,
        "faqs": faqs,
        "knowledge": knowledge,
    }
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"courses={len(courses)} batches={sum(len(c['batches']) for c in courses)} "
          f"faqs={len(faqs)} knowledge={len(knowledge)}")
    print("fee checks:", "all consistent" if not problems else "\n".join(problems))
    return 0


if __name__ == "__main__":
    sys.exit(main())
