import pytest
from sqlalchemy import select

from app.models import ChatMessage


@pytest.mark.parametrize("message", [
    "What are your timings?", "Coaching kitne baje open hoti hai?", "Class ka time kya hai?",
    "When do classes start?", "class timings", "timmings kya hain", "کلاس کے اوقات کیا ہیں؟",
])
def test_timing_phrasings(ask, message):
    body = ask(message)
    assert body["matched_category"] == "schedule"
    for slot in ("09:00-11:30", "15:00-17:30", "17:30-20:30"):
        assert slot in body["answer"]


@pytest.mark.parametrize("message", [
    "What is the fee for Python?", "python ki fees kitni hai", "pyhton fess", "how much is the python course",
    "Python course kitne ka hai", "bhai python ka course karna hai kitne paise lagenge", "پائتھون python کی فیس کتنی ہے",
])
def test_fee_phrasings(ask, message):
    body = ask(message)
    assert body["matched_category"] == "fees"
    assert "PKR 5,000" in body["answer"] and "PKR 21,000" in body["answer"]


@pytest.mark.parametrize("message,expected", [
    ("Class 10 Science ki fee kya hai?", "PKR 74,500"),
    ("fee of 9th general", "PKR 61,000"),
    ("8th class fees", "PKR 55,000"),
    ("first year pre medical fee", "PKR 84,500"),
    ("2nd year pre engineering fees", "PKR 89,500"),
    ("MDCAT fee", "PKR 39,000"),
    ("spoken english fee", "PKR 16,000"),
])
def test_exact_course_fees(ask, message, expected):
    assert expected in ask(message)["answer"]


@pytest.mark.parametrize("message,expected", [
    ("What courses are available?", "Calligraphy"),
    ("Where is the coaching center located?", "Block 13"),
    ("coaching kahan hai", "Block 13"),
    ("How can a student contact the institute?", "+92 300 0000001"),
    ("What are the admission requirements?", "joining fee"),
    ("admission kaise hota hai", "submit the form"),
    ("Are weekend classes available?", "Weekend batches"),
    ("What is the duration of MDCAT course?", "3 months"),
    ("first year computer science eligibility", "minimum 45%"),
    ("new admissions last date", "31 July 2027"),
    ("library timings", "09:00-20:00"),
    ("do you have computer lab", "20 computers"),
    ("Is there a hostel?", "No hostel"),
    ("is there any discount on python course", "full payment discount"),
    ("class 9 science monday timetable", "Mon: Maths, Physics, English"),
    ("Do you have O level classes", "No Cambridge"),
    ("who is the director", "Kamran Siddiqui"),
    ("Can I join MDCAT preparation after intermediate?", "MDCAT Foundation"),
    ("My child got 85%. Any scholarship?", "25%"),
    ("We cannot afford the full fee.", "up to 50%"),
    ("When must I pay each month?", "10th"),
    ("Is there a test before admission?", "free test"),
    ("Can you confirm my seat now?", "can't confirm a seat"),
    ("Can you guarantee A-1 grade?", "No."),
    ("is the institute open on sunday", "Sunday office closed"),
    ("what time does the office close", "08:00-21:00"),
    ("mujhe english seekhni hai", "Spoken English"),
    ("do you teach biology for class 9", "Biology"),
    ("Evening batch for intermediate?", "17:30-20:30"),
    ("is SYNCX registered with the board", "does not register"),
    ("admission open hain?", "31 March 2027"),
    ("kya larkiyon ke liye alag batch hai", "not guaranteed"),
])
def test_common_questions(ask, message, expected):
    answer = ask(message)["answer"]
    if expected == "Calligraphy":  # belongs to the other institute, so must be absent
        assert "Basic Programming (Python)" in answer and expected not in answer
    else:
        assert expected in answer


@pytest.mark.parametrize("message", [
    "what is the capital of France", "do you have swimming classes", "swimming classes timings",
    "french course fee", "german language class", "car driving course", "asdfgh qwerty",
])
def test_unanswerable_questions_fall_back_with_contact(ask, message):
    body = ask(message)
    assert body["matched_category"] == "fallback" and body["confidence"] == 0
    assert body["requires_human_support"] and "+92 300 0000001" in body["answer"]
    assert "PKR" not in body["answer"]


def test_missing_grade_is_not_invented(ask):
    body = ask("class 5 fee")
    assert "No course for Grade 5" in body["answer"] and "PKR" not in body["answer"]


def test_ambiguous_question_then_clarification(ask):
    first = ask("fees kitni hai")
    assert first["needs_clarification"] and "PKR" not in first["answer"]
    second = ask("class 9", first["session_id"])
    assert second["needs_clarification"] and "PKR 69,000" in second["answer"] and "PKR 61,000" in second["answer"]
    third = ask("science", first["session_id"])
    assert "PKR 69,000" in third["answer"] and "PKR 61,000" not in third["answer"]


def test_follow_up_uses_session(ask):
    sid = ask("python fee")["session_id"]
    body = ask("iski duration?", sid)
    assert "3 months" in body["answer"] and body["session_id"] == sid
    assert "SCH-M" in ask("What are your class timings?", sid)["answer"]


def test_unknown_or_foreign_session_id_starts_fresh(ask):
    foreign = ask("hi", slug="other-academy")["session_id"]
    for bad in (foreign, "made-up"):
        assert ask("hi", bad)["session_id"] != bad


def test_next_intake_skips_past_dates(ask, monkeypatch):
    from datetime import date

    from app.services import chatbot_service
    monkeypatch.setattr(chatbot_service, "current_date", lambda: date(2027, 2, 1))
    assert "5 April 2027" in ask("when does python start")["answer"]
    monkeypatch.setattr(chatbot_service, "current_date", lambda: date(2029, 1, 1))
    assert "no upcoming date" in ask("when does python start")["answer"]


def test_seat_is_never_confirmed(ask):
    body = ask("can you confirm my seat in python")
    assert "can't confirm a seat" in body["answer"] and body["requires_human_support"]


def test_institutes_are_isolated_in_chat(ask):
    assert "canteen" in ask("is there a canteen", slug="other-academy")["answer"]
    assert ask("is there a canteen")["matched_category"] == "fallback"
    assert "PKR 1,234" in ask("calligraphy fee", slug="other-academy")["answer"]
    assert ask("calligraphy fee")["matched_category"] == "fallback"
    assert "PKR 5,000" not in ask("python fee", slug="other-academy")["answer"]


def test_messages_are_stored_with_sensitive_numbers_removed(ask, db):
    ask("my CNIC is 42101-1234567-1 and card 4111 1111 1111 1111, python fee")
    stored = db.scalar(select(ChatMessage.student_message))
    assert "1234567" not in stored and "4111" not in stored
    assert db.scalar(select(ChatMessage.source_reference)) is not None


@pytest.mark.parametrize("payload", [
    {}, {"institute_slug": "demo-coaching"}, {"institute_slug": "demo-coaching", "message": "   "},
    {"institute_slug": "demo-coaching", "message": "x" * 501},
    {"institute_slug": "BAD SLUG", "message": "hi"},
    {"institute_slug": "demo-coaching", "message": "hi", "institute_id": 2},
])
def test_invalid_input(client, payload):
    response = client.post("/api/v1/chat", json=payload)
    assert response.status_code == 422 and response.json()["error"]["code"] == "validation_error"


def test_sql_injection_is_just_text(ask, client):
    ask("'; DROP TABLE courses; --")
    assert len(client.get("/api/v1/institutes/demo-coaching/courses").json()["data"]) == 26


@pytest.mark.parametrize("name", ["Grade 9 Science Group", "Grade 9 General Group"])
def test_tapping_a_suggestion_answers_it(client, name):
    body = {"institute_slug": "demo-coaching", "message": "What is the fee for class 9?"}
    first = client.post("/api/v1/chat", json=body).json()
    assert name in first["suggestions"]
    reply = client.post("/api/v1/chat", json={**body, "session_id": first["session_id"], "message": name}).json()
    assert reply["matched_category"] == "fees" and name in reply["answer"]
