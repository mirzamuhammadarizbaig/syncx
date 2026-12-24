"""Turn English, Roman Urdu and Urdu messages into a small set of canonical tokens.

The vocabulary here is about education in general; nothing is specific to one institute.
"""
from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable

from rapidfuzz.distance import DamerauLevenshtein

# Multi-word expressions, replaced before splitting into tokens. Order matters.
PHRASES: list[tuple[str, str]] = [
    ("computer science", "compsci"), ("pre medical", "premedical"), ("pre engineering", "preengineering"),
    ("premed", "premedical"), ("first year", "year1"), ("1st year", "year1"), ("second year", "year2"),
    ("2nd year", "year2"), ("o level", "cambridge"), ("a level", "cambridge"),
    ("kitne baje", "timing"), ("kis time", "timing"), ("kis waqt", "timing"), ("what time", "timing"),
    ("kab tak", "when until"), ("how long", "duration"), ("kitne mahine", "duration"),
    ("kitne months", "duration"), ("kitne maheene", "duration"), ("kitne ka", "howmuch"),
    ("kab se", "when start"), ("kab shuru", "when start"), ("how much", "howmuch"),
    ("phone number", "phone"), ("contact number", "contact phone"), ("e mail", "email"),
    ("what is the cost", "fee"), ("day off", "holiday"),
    ("cannot afford", "afford"), ("cant afford", "afford"), ("can not afford", "afford"),
    ("a 1 grade", "marks"), ("a1 grade", "marks"), ("a one grade", "marks"),
    ("test before admission", "placement test"), ("admission test", "placement test"),
    ("who teaches", "teacher"), ("who teach", "teacher"), ("kon parhata", "teacher"),
    ("kaun parhata", "teacher"), ("kon padhata", "teacher"),
    ("پری میڈیکل", "premedical"), ("پری انجینئرنگ", "preengineering"), ("کمپیوٹر سائنس", "compsci"),
    ("کتنے بجے", "timing"), ("کب سے", "when start"), ("کب شروع", "when start"), ("فرسٹ ایئر", "year1"),
    ("سیکنڈ ایئر", "year2"),
]

_GROUPS: dict[str, str] = {
    "fee": "paise paisay paisa fee fees feez fis fess charges charge cost price tuition فیس فیسیں",
    "monthly": "monthly mahana month months mahine ماہانہ",
    "total": "total pura poora complete overall",
    "timing": "timing timings time times waqt wakt schedule hours اوقات وقت ٹائم ٹائمنگ",
    "timetable": "timetable routine period periods",
    "when": "when kab کب",
    "start": "start starts starting begin begins shuru intake session شروع",
    "duration": "duration lambi lamba arsa mudat مدت دورانیہ",
    "eligibility": "eligibility eligible requirement requirements criteria qualification minimum marks اہلیت",
    "syllabus": "syllabus subjects subject topics outline mazameen مضامین نصاب",
    "certificate": "certificate certificates sanad سرٹیفکیٹ",
    "course": "course courses program programs programme programmes کورس کورسز",
    "offer": "offer offers offered available availability teach teaches parhate padhate karwate karate karwaya",
    "where": "where kahan kidhar کہاں کدھر",
    "address": "address location located situated pata پتہ ایڈریس",
    "contact": "contact reach call rabta رابطہ",
    "phone": "phone number نمبر فون",
    "email": "email mail",
    "whatsapp": "whatsapp",
    "website": "website site",
    "office": "office reception دفتر",
    "open": "open opens opening khulta khulti khulte close closes closing band کھلتا",
    "weekend": "weekend weekends saturday sunday hafta اتوار",
    "batch": "batch batches shift shifts بیچ",
    "class": "class classes grade jamat jamaat کلاس کلاسز جماعت",
    "admission": "admission admissions enroll enrol enrollment enrolment register registration apply dakhla داخلہ",
    "document": "document documents docs papers kaghzat دستاویزات",
    "discount": "discount discounts concession riayat رعایت",
    "scholarship": "scholarship scholarships wazifa وظیفہ اسکالرشپ",
    "sibling": "sibling siblings brother sister bhai_behan",
    "refund": "refund refunds wapas wapis واپس",
    "late": "late fine penalty",
    "seat": "seat seats jagah نشست سیٹ",
    "teacher": "teacher teachers faculty staff استاد",
    "science": "science sciences سائنس",
    "general": "general arts humanities جنرل",
    "premedical": "medical",
    "preengineering": "engineering",
    "compsci": "cs",
    "commerce": "commerce کامرس",
    "matric": "matric matriculation میٹرک",
    "inter": "inter intermediate fsc انٹر",
    "ics": "ics",
    "math": "math maths mathematics riyazi ریاضی",
    "ref": "it its iska iski uska uski isko usko isme usme",
    "when_date": "date dates tareekh تاریخ",
    "girl": "girl girls female females larki larkiyan larkiyon larkion ladki ladkiyan ladkiyon لڑکیاں",
    "payment": "pay paying payment payments paid jama",
    "separate": "separate alag",
    "guarantee": "guarantee guaranteed guarantees",
    "holiday": "holiday holidays chutti chuttiyan چھٹی",
}
LEXICON: dict[str, str] = {word: canon for canon, words in _GROUPS.items() for word in words.split()}

NUMBER_WORDS = {"nine": "9", "nauvi": "9", "nawi": "9", "naveen": "9", "ten": "10", "dasvi": "10", "dasveen": "10",
                "six": "6", "seven": "7", "eight": "8", "chatti": "6", "satvi": "7", "aathvi": "8",
                "نویں": "9", "دسویں": "10", "ix": "9", "viii": "8", "vii": "7"}

STOPWORDS = frozenset("""
a an the is are am was be been being do does did can could will would shall should may might has have had
i we you u ur your yours my me our us they them their he she his her this that these those there here
of for to in on at by with from about into as or if so then than too also very just only
and aur or ya
what which who whom whose why how whats hows many much some any every each all
please plz pls kindly tell know want need wanted looking give show get got let ask asking
hello hi hey dear sir madam maam bhai jee ji ok okay yes no not
hai hain ha he hein ho hoga hogi honge hota hoti hote tha thi the
kya kia ka ki kay ke ko se say mein main mai men par pe tak bhi to tou na nahi nai han haan
ap aap apka apki apke aapka aapki aapke tum tumhara hum hamara hamari mera meri mere mujhe muje hume hamein
batao batain batayen bataye bataiye bataein bata btao btaen dein den de do dijiye chahiye chahye chaiye
kitna kitni kitne ktna ktni ktne konsa konsi konse kaunsa kaunsi kaunse kon kis
wala wali wale kar karo karna karni karte karta karti kerna sakta sakti sakte skta skti skte milta milti milte
liye lye koi kuch sab baray bare barey
lagenge lagega lagay lagte lagta lage hoon hun raha rahi rahe gaya gayi
after before since must confirm now got get each every my seekhna seekhni sikhna sikhni learn learning
ہے ہیں ہو کیا کی کا کے کو سے میں پر آپ مجھے ہمیں بتائیں بتاؤ چاہیے کتنی کتنا کتنے کون سے سا سی ہوتا ہوتی ہوتے اور
institute coaching centre center academy tuition_center کوچنگ سینٹر ادارہ
""".split())

ROMAN_URDU_MARKERS = frozenset("""hai hain kya kia ka ki ke kitni kitna kitne ktni kab kahan kidhar batao bataen
mujhe aap apka chahiye baje nahi kaise kaisay konsa konse milta milti hoti hota wapas dakhla""".split())

_URDU = re.compile(r"[\u0600-\u06FF]")


def detect_language(text: str) -> str:
    if _URDU.search(text):
        return "ur"
    words = set(re.findall(r"[a-z]+", text.lower()))
    return "roman_ur" if words & ROMAN_URDU_MARKERS else "en"


def _prepare(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).lower()
    text = text.translate(str.maketrans({"ي": "ی", "ك": "ک", "’": "'", "۔": " ", "؟": " ", "،": " "}))
    text = re.sub(r"(?<=[a-z])'s\b", "", text).replace("'", "")
    text = re.sub(r"(?<=\d),(?=\d{3})", "", text)
    text = re.sub(r"[^\w\u0600-\u06FF]+", " ", text).replace("_", " ")
    text = re.sub(r"([a-z])\1{2,}", r"\1", text)                       # feeees -> fes (fixed by spelling)
    text = re.sub(r"\b(class|grade)(\d{1,2})", r"\1 \2", text)          # class9 -> class 9
    text = f" {' '.join(text.split())} "
    for phrase, replacement in PHRASES:
        text = text.replace(f" {phrase} ", f" {replacement} ")
    text = re.sub(r" (\d{1,2})(?:st|nd|rd|th|vi|vin|veen)(?= )",
                  lambda m: f" class {m.group(1)}" if 1 <= int(m.group(1)) <= 12 else m.group(0), text)
    return text.strip().replace("class class", "class")


def _correct(token: str, vocabulary: set[str]) -> str:
    """Fix a misspelling only when exactly one known word is closest."""
    if len(token) < 4 or not token.isascii() or not token.isalpha():
        return token
    limit = 1 if len(token) < 8 else 2
    scored: list[tuple[int, str]] = []
    for word in vocabulary:
        if abs(len(word) - len(token)) <= limit and word[0] == token[0]:
            distance = DamerauLevenshtein.distance(token, word, score_cutoff=limit)
            if distance <= limit:
                scored.append((distance, word))
    if not scored:
        return token
    best = min(score for score, _ in scored)
    canon = {LEXICON.get(word, word) for score, word in scored if score == best}
    return canon.pop() if len(canon) == 1 else token


def tokenize(text: str, extra_vocabulary: Iterable[str] = ()) -> list[str]:
    """Canonical content tokens, in order. ``extra_vocabulary`` is the institute's own words."""
    extra = set(extra_vocabulary)
    known = set(LEXICON) | extra
    tokens: list[str] = []
    for raw in _prepare(text).split():
        token = NUMBER_WORDS.get(raw, raw)
        if token not in known and token not in STOPWORDS:
            token = _correct(token, known)
        token = LEXICON.get(token, token)
        if token not in STOPWORDS:
            tokens.append(token)
    return tokens
