"""Hand-written matching metadata for the SYNCX handbook.

Aliases, keywords and alternative phrasings only help the bot *find* an answer.
The extra FAQ answers below restate handbook text and carry their page number.
"""
from __future__ import annotations


def _m(aliases: list[str] | None = None, **facets: object) -> dict:
    return {"facets": facets, "aliases": aliases or []}


COURSE_META: dict[str, dict] = {
    "SCH-06": _m(grade=6, level="school"),
    "SCH-07": _m(grade=7, level="school"),
    "SCH-08": _m(grade=8, level="school"),
    "SCH-09S": _m(grade=9, stream="science", level="school"),
    "SCH-09G": _m(grade=9, stream="general", level="school"),
    "SCH-10S": _m(grade=10, stream="science", level="school"),
    "SCH-10G": _m(grade=10, stream="general", level="school"),
    "INT-11PM": _m(grade=11, stream="premedical", level="intermediate"),
    "INT-11PE": _m(grade=11, stream="preengineering", level="intermediate"),
    "INT-11CS": _m(grade=11, stream="computerscience", level="intermediate"),
    "INT-12PM": _m(grade=12, stream="premedical", level="intermediate"),
    "INT-12PE": _m(grade=12, stream="preengineering", level="intermediate"),
    "INT-12CS": _m(grade=12, stream="computerscience", level="intermediate"),
    "COM-11": _m(grade=11, stream="commerce", level="intermediate"),
    "COM-12": _m(grade=12, stream="commerce", level="intermediate"),
    "TST-MD": _m(["mdcat", "medical entry test", "mdcat preparation"]),
    "TST-EC": _m(["ecat", "engineering entry test", "ecat preparation"]),
    "LNG-ENG": _m(["english language", "english course", "english language course"]),
    "LNG-SPK": _m(["spoken english", "english speaking", "speaking english"]),
    "CMP-FUN": _m(["computer fundamentals", "basic computer", "computer basics"]),
    "CMP-OFF": _m(["ms office", "microsoft office", "excel", "powerpoint"]),
    "CMP-PY": _m(["python", "basic programming", "programming course"]),
    "CMP-WEB": _m(["web development", "web design", "website course", "javascript", "html"]),
    "FND-MTH": _m(["mathematics foundation", "math foundation", "maths foundation"]),
    "CRS-PHY": _m(["physics crash", "physics crash course"]),
    "CRS-CHM": _m(["chemistry crash", "chemistry crash course"]),
}


def _f(category: str, alternatives: list[str] | None = None, keywords: list[str] | None = None,
       course: str | None = None) -> dict:
    return {"category": category, "alternatives": alternatives or [], "keywords": keywords or [], "course": course}


FAQ_ALIASES: dict[int, dict] = {
    1: _f("location", ["coaching kahan hai", "aap ka address kya hai", "where are you", "کوچنگ کہاں ہے"], ["location", "address"]),
    2: _f("about", ["how old is the institute", "coaching kab se hai"], ["established"]),
    3: _f("about", ["are you a school"], ["school", "college"]),
    4: _f("courses", ["which courses are available", "konse courses hain"], []),
    5: _f("about", ["which board", "karachi board preparation"], ["board", "bsek", "biek"]),
    6: _f("about", ["cambridge", "o level classes", "a level classes"], ["cambridge"]),
    7: _f("about", ["language of teaching", "urdu medium or english medium"], ["medium"]),
    27: _f("fees", ["admission fee kitni hai", "how much is admission fee"], []),
    28: _f("discounts", ["scholarship milti hai", "merit scholarship", "can poor students get help", "need based assistance", "fee concession"], ["scholarship"]),
    29: _f("discounts", ["brother sister discount", "behan bhai discount", "second child discount"], ["sibling"]),
    30: _f("discounts", ["can two discounts be used together"], ["combine"]),
    31: _f("admission", ["free demo class", "trial class le sakte hain", "demo lecture"], ["trial", "demo"]),
    33: _f("students", ["girls allowed", "larkiyan parh sakti hain", "is it co education"], ["female", "girls"]),
    34: _f("students", ["separate girls batch", "boys and girls separate"], ["girls", "boys", "separate"]),
    36: _f("classes", ["online classes hoti hain", "can i study from home"], ["online"]),
    37: _f("rules", ["minimum attendance", "attendance kitni zaroori hai"], ["attendance"]),
    38: _f("rules", ["i missed a class", "absent ho jaye to"], ["missed", "absent"]),
    39: _f("study", ["do you give notes", "notes milte hain"], ["notes"]),
    40: _f("study", ["are books included", "kitabein milti hain"], ["textbooks", "books"]),
    41: _f("exams", ["test kab hote hain", "weekly test"], ["test"]),
    42: _f("parents", ["parent teacher meeting", "can i meet the teacher", "ptm"], ["parents", "meeting"]),
    43: _f("classes", ["class size", "students per class", "ek class mein kitne bache"], ["size"]),
    47: _f("admission", ["documents for admission", "admission ke liye kya documents chahiye", "kaghzat"], ["documents"]),
    48: _f("admission", ["admission process", "admission kaise hota hai", "how to enroll", "registration process", "داخلہ کیسے ہوگا"], ["apply"]),
    49: _f("admission", ["placement test", "test before joining", "admission test hota hai"], ["placement"]),
    50: _f("admission", ["is admission guaranteed"], ["guarantee"]),
    51: _f("about", ["guarantee of a grade", "guarantee marks"], ["guarantee", "marks"]),
    52: _f("certificates", ["certificate milta hai"], ["certificate"]),
    53: _f("payments", ["how to pay fees", "fee kaise jama karein", "easypaisa bank transfer"], ["payment"]),
    54: _f("payments", ["fee due date", "fee kab jama karni hai", "last date to pay fee", "when do i pay every month"], ["due"]),
    55: _f("payments", ["late fine", "fee late ho jaye to"], ["late"]),
    56: _f("payments", ["can i get my fee back", "fee wapas milegi"], ["refund", "withdraw"]),
    57: _f("payments", ["deposit wapas milta hai"], ["deposit"]),
    58: _f("payments", ["registration fee wapas"], ["registration", "refundable"]),
    59: _f("discounts", ["early bird discount", "jaldi admission discount"], ["early"]),
    60: _f("schedule", ["next batch kab shuru hoga", "new batch date"], []),
    61: _f("facilities", ["pick and drop", "van service", "bus service"], ["transport"]),
    62: _f("facilities", ["accommodation", "rehne ki jagah"], ["hostel"]),
    63: _f("facilities", ["science lab", "physics lab"], ["laboratory", "lab"]),
    64: _f("facilities", ["library hai"], ["library"]),
    65: _f("rules", ["can i bring my phone", "mobile la sakte hain"], ["mobile", "phone"]),
    66: _f("contact", ["office hours", "office kab khulta hai", "reception timings"], ["office"]),
}
for _n, _code in {8: "SCH-06", 9: "SCH-07", 10: "SCH-08", 14: "INT-11PM", 15: "INT-11PE", 16: "INT-11CS",
                  17: "INT-12PM", 18: "INT-12PE", 19: "INT-12CS", 20: "COM-11", 21: "COM-12", 22: "TST-MD",
                  23: "TST-EC", 24: "LNG-SPK", 25: "CMP-PY", 26: "CMP-WEB", 44: "TST-MD", 45: "TST-EC",
                  46: "CMP-PY"}.items():
    FAQ_ALIASES[_n] = _f("course_fee", course=_code)
for _n in (11, 12):
    FAQ_ALIASES[_n] = _f("course_fee")


def _extra(key: str, question: str, answer: str, category: str, page: int, section: str,
           alternatives: list[str], keywords: list[str]) -> dict:
    return {"external_key": key, "question": question, "answer": answer, "category": category,
            "alternatives": alternatives, "keywords": keywords,
            "source_reference": section, "source_page": page}


EXTRA_FAQS: list[dict] = [
    _extra("x-ramadan", "What are the Ramadan timings?",
           "Temporary Ramadan timings: SCH-M 09:00-11:00; SCH-A 14:00-16:00; INT-M 08:30-11:00; INT-A 13:30-16:00; "
           "INT-E and TST-E 21:00-23:00; TST-W 10:00-13:00; SC-M 10:00-11:15; SC-E 21:00-22:15; SC-W 13:30-15:45; "
           "CR-A 14:00-16:00; CR-W 10:00-13:00. Parents must approve late-evening attendance for minors.",
           "schedule", 46, "Section 13, Ramadan timings", ["ramzan timing", "رمضان اوقات"], ["ramadan"]),
    _extra("x-admission-dates", "When are admissions open and what is the last date?",
           "School admissions: 15 January to 31 March 2027. Intermediate and Commerce admissions: 1 June to "
           "31 July 2027. Short and entry test courses: open until the Saturday before each intake, if seats remain.",
           "admission", 46, "Section 13", ["admission last date", "admission kab khulenge", "admission deadline",
                                          "admissions kab tak hain", "when does admission start", "are admissions open", "admission open hain"],
           ["deadline", "last date"]),
    _extra("x-requirements", "What are the admission requirements?",
           "All programmes: admission form, photos, identity documents, latest result where applicable, an available "
           "seat and the joining fee. School: previous grade passed. Intermediate and Commerce: meet the matric or "
           "First Year condition of the course. Entry tests: relevant intermediate group, appearing or completed. "
           "Short and crash courses: the age, grade or skill condition of the course.",
           "admission", 55, "Section 16A, Admission requirements",
           ["admission ke liye kya chahiye", "admission criteria", "eligibility for admission"], ["requirements"]),
    _extra("x-library-hours", "What are the library timings?",
           "The library and study area is open 09:00-20:00, Monday to Saturday.", "facilities", 44, "Section 10",
           ["library hours", "library kab khulti hai", "study area timings"], ["library"]),
    _extra("x-computer-lab", "Is there a computer lab?",
           "Yes. The computer laboratory has 20 computers (one per student in computer course sessions) and is used "
           "by computer courses, Computer Science groups and school Computer periods.", "facilities", 44,
           "Section 10", ["computer laboratory", "computer lab hai"], ["computer", "lab"]),
    _extra("x-discounts", "What discounts are available?",
           "Annual programmes (school, intermediate, Commerce): sibling, merit or need-based (only the highest), plus "
           "early admission and full payment discounts. Short, crash and entry test courses qualify only for the "
           "full payment discount: 5% off tuition paid in advance, for courses of 3 months or more.",
           "discounts", 34, "Section 4", ["is there any discount", "discount milta hai", "fee discount", "fee concession"],
           ["discount"]),
    _extra("x-board-registration", "Do you register students with the board?",
           "No. SYNCX is a coaching centre, not a school, college or examination board, and it does not register "
           "students with BSEK or BIEK. Register through your own school or college, or as a private candidate "
           "under the board's rules.", "about", 4, "Section 1",
           ["is the institute registered with the board", "board registration", "bsek biek registration"], []),
    _extra("x-need-based", "We cannot afford the full fee. Is there any financial help?",
           "Need-based assistance of up to 50% of tuition is available for annual programmes. It needs an "
           "application, documents and an interview. Seats are limited and approval is not guaranteed.",
           "discounts", 34, "Section 4", ["financial assistance", "fee maafi", "need based scholarship"],
           ["afford", "assistance"]),
    _extra("x-vacation", "When are the vacations?",
           "Summer vacation (school programmes): 1-30 June 2027. Winter vacation (all): 25-31 December 2027. "
           "Dates are plans and may change through official announcements.",
           "calendar", 46, "Section 13", ["summer vacation", "winter vacation", "chuttiyan kab hain"], ["vacation"]),
    _extra("x-doubt", "Are there doubt clearing sessions?",
           "Yes: Tuesday and Thursday, 30 minutes after each batch on campus, plus two online sessions a week.",
           "support", 44, "Section 11", ["extra help for weak students", "doubt session"], ["doubt"]),
    _extra("x-ac", "Are classrooms air-conditioned?",
           "Most batches use air-conditioned classrooms, but AC is not guaranteed in every room and may stop "
           "during power outages.", "facilities", 44, "Section 10", ["is there ac", "ac hai"], ["ac", "conditioned"]),
    _extra("x-withdraw", "How do I withdraw from a course?",
           "Submit a signed withdrawal form, return the ID card and library items, and clear dues. Tuition refund: "
           "100% of first month before the first class, 50% within 7 calendar days of the first class, and no refund "
           "for the current month after that.", "payments", 45, "Section 12",
           ["course chorna hai", "cancel admission", "leave the course"], ["withdraw", "cancel"]),
    _extra("x-grading", "What is the grading system?",
           "Internal grades: A-1 80-100, A 70 to below 80, B 60 to below 70, C 50 to below 60, D 40 to below 50, "
           "E 33 to below 40, F below 33.", "exams", 43, "Section 9", ["grades kaise milte hain"], ["grading", "grade"]),
    _extra("x-faculty", "Who are the teachers?",
           "Director: Mr. Kamran Siddiqui; Academic Coordinator: Ms. Sadia Farooqui; Admission Officer: "
           "Mr. Bilal Ahmed. Teachers: Mathematics: Mr. Faisal Raza; Physics: Mr. Usman Qureshi; Chemistry: Ms. Hina Sheikh; Biology: "
           "Dr. Mariam Ali; Computer Science: Mr. Hamza Khan; English: Ms. Ayesha Noor. These are fictional "
           "demonstration profiles.", "faculty", 40, "Section 6", ["faculty", "teachers kaun hain", "staff", "who is the director", "academic coordinator"],
           ["teacher", "faculty", "director"]),
    _extra("x-dress", "Is there a dress code?",
           "Wear neat, modest clothing and carry the ID card.", "rules", 42, "Section 8",
           ["uniform", "uniform hai"], ["dress", "uniform"]),
]

# (key, title, category, page to start searching, first heading, heading that ends the section)
KB_SECTIONS: list[tuple[str, str, str, int, str, str]] = [
    ("kb-about", "About SYNCX: history, mission and teaching", "about", 4, "2. About Us", "Academic achievements"),
    ("kb-achievements", "Academic achievements (illustrative)", "about", 5, "Academic achievements", "3. Course Catalogue"),
    ("kb-faculty", "Faculty and administration", "faculty", 40, "6. Faculty", "7. Admission Procedure"),
    ("kb-admission", "Admission procedure and required documents", "admission", 41, "7. Admission Procedure", "8. Rules"),
    ("kb-rules", "Rules and regulations", "rules", 42, "8. Rules", "9. Examination"),
    ("kb-exams", "Examination and assessment system", "exams", 43, "9. Examination", "10. Facilities"),
    ("kb-entry-timetable", "MDCAT and ECAT weekly session plan", "schedule", 39, "MDCAT and ECAT students", "Short courses"),
    ("kb-facilities", "Facilities", "facilities", 44, "10. Facilities", "11. Student Support"),
    ("kb-support", "Student support services", "support", 44, "11. Student Support", "12. Payment"),
    ("kb-payments", "Payment and refund policies", "payments", 45, "12. Payment", "13. Holidays"),
    ("kb-calendar", "Holidays and annual calendar", "calendar", 46, "13. Holidays", "14. Frequently"),
    ("kb-discounts", "Discounts, scholarships and other charges", "discounts", 34, "Other charges", "Worked examples"),
]
