"""Reply templates (English, Roman Urdu, Urdu). Facts are filled in from the database only."""
from __future__ import annotations

TEXT: dict[str, dict[str, str]] = {
    "greeting": {
        "en": "Hello! I can help with courses, fees, timings, admissions and contact details for {name}.",
        "roman_ur": "Assalam o alaikum! Main {name} ke courses, fees, timings, admission aur contact mein madad kar sakta hoon.",
        "ur": "السلام علیکم! میں {name} کے کورسز، فیس، اوقات، داخلہ اور رابطے کے بارے میں مدد کر سکتا ہوں۔"},
    "thanks": {"en": "You're welcome! Ask me anything else about {name}.",
               "roman_ur": "Khushi hui! {name} ke baare mein kuch aur poochna ho to batayen.",
               "ur": "خوش آمدید! مزید کچھ پوچھنا ہو تو بتائیں۔"},
    "fallback": {
        "en": "I'm not completely sure about that information. Please contact the institute directly for confirmation.",
        "roman_ur": "Is baare mein mere paas tasdeeq shuda maloomat nahi hain. Baraye meharbani institute se rabta karein.",
        "ur": "اس بارے میں میرے پاس تصدیق شدہ معلومات نہیں ہیں۔ براہِ کرم ادارے سے رابطہ کریں۔"},
    "which_course": {"en": "Which course do you mean? {options}",
                     "roman_ur": "Aap kis course ka pooch rahe hain? {options}",
                     "ur": "آپ کس کورس کے بارے میں پوچھ رہے ہیں؟ {options}"},
    "which_one": {"en": "Which one do you mean?", "roman_ur": "Aap kis wale ka pooch rahe hain?",
                  "ur": "آپ کس والے کے بارے میں پوچھ رہے ہیں؟"},
    "did_you_mean": {"en": "Do you mean one of these?", "roman_ur": "Kya aap in mein se koi pooch rahe hain?",
                     "ur": "کیا آپ ان میں سے کوئی پوچھ رہے ہیں؟"},
    "no_grade": {"en": "No course for Grade {grade} is listed. Listed school and intermediate grades: {grades}.",
                 "roman_ur": "Grade {grade} ka koi course listed nahi hai. Listed grades: {grades}.",
                 "ur": "گریڈ {grade} کا کوئی کورس درج نہیں۔ دستیاب گریڈز: {grades}۔"},
    "seat": {"en": "I can't confirm a seat. The admission office must verify eligibility, documents, availability and payment.",
             "roman_ur": "Main seat confirm nahi kar sakta. Admission office eligibility, documents, seat aur payment check karega.",
             "ur": "میں نشست کی تصدیق نہیں کر سکتا۔ داخلہ دفتر اہلیت، دستاویزات، نشست اور ادائیگی کی تصدیق کرے گا۔"},
    "contact_line": {"en": "Contact: {contact}", "roman_ur": "Rabta: {contact}", "ur": "رابطہ: {contact}"},
    "courses": {"en": "Available courses:", "roman_ur": "Dastiyab courses:", "ur": "دستیاب کورسز:"},
    "timings": {"en": "Class timings:", "roman_ur": "Class timings:", "ur": "کلاس کے اوقات:"},
    "office": {"en": "Office hours: {hours}", "roman_ur": "Office timings: {hours}", "ur": "دفتر کے اوقات: {hours}"},
    "intakes": {"en": "Next intake dates:", "roman_ur": "Agli intake dates:", "ur": "اگلے داخلے کی تاریخیں:"},
    "weekend_list": {"en": "Weekend batches are offered for: {courses}. Other courses run on weekdays.",
                     "roman_ur": "Weekend batches in courses mein hain: {courses}. Baqi courses weekdays par hain.",
                     "ur": "ویک اینڈ بیچ ان کورسز میں ہیں: {courses}۔ باقی کورسز ہفتے کے دنوں میں ہیں۔"},
    "no_weekend": {"en": "{name} has no weekend batch. It runs: {batches}.",
                   "roman_ur": "{name} ka weekend batch nahi hai. Timings: {batches}.",
                   "ur": "{name} کا ویک اینڈ بیچ نہیں ہے۔ اوقات: {batches}۔"},
    "address": {"en": "{name} is at {address}.", "roman_ur": "{name} ka address: {address}.",
                "ur": "{name} کا پتہ: {address}۔"},
}

LABELS: dict[str, dict[str, str]] = {
    "per_month": {"en": "per month for {months} months", "roman_ur": "mahana, {months} months ke liye",
                  "ur": "ماہانہ، {months} ماہ کے لیے"},
    "once": {"en": "One-time", "roman_ur": "Ek dafa", "ur": "ایک بار"},
    "deposit": {"en": "Refundable deposit", "roman_ur": "Refundable deposit", "ur": "قابلِ واپسی ڈپازٹ"},
    "total": {"en": "Total without deposit", "roman_ur": "Total (deposit ke baghair)", "ur": "کل رقم (ڈپازٹ کے بغیر)"},
    "joining": {"en": "Due at joining", "roman_ur": "Admission ke waqt", "ur": "داخلے کے وقت"},
    "admission": {"en": "admission", "roman_ur": "admission", "ur": "داخلہ"},
    "registration": {"en": "registration", "roman_ur": "registration", "ur": "رجسٹریشن"},
    "materials": {"en": "study materials", "roman_ur": "study material", "ur": "مواد"},
    "exam": {"en": "exam", "roman_ur": "exam", "ur": "امتحان"},
    "lab": {"en": "lab", "roman_ur": "lab", "ur": "لیب"},
    "duration": {"en": "Duration", "roman_ur": "Duration", "ur": "مدت"},
    "eligibility": {"en": "Eligibility", "roman_ur": "Eligibility", "ur": "اہلیت"},
    "batches": {"en": "Batches", "roman_ur": "Batches", "ur": "بیچ"},
    "subjects": {"en": "Subjects", "roman_ur": "Subjects", "ur": "مضامین"},
    "certificate": {"en": "Certificate", "roman_ur": "Certificate", "ur": "سرٹیفکیٹ"},
    "next_intake": {"en": "Next intake", "roman_ur": "Agli intake", "ur": "اگلا داخلہ"},
    "no_intake": {"en": "no upcoming date is published", "roman_ur": "agli date abhi publish nahi hui",
                  "ur": "اگلی تاریخ ابھی شائع نہیں ہوئی"},
}


def t(key: str, language: str, **values: object) -> str:
    return TEXT[key][language].format(**values)


def label(key: str, language: str, **values: object) -> str:
    return LABELS[key][language].format(**values)
