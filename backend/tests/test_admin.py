from datetime import datetime, timedelta, timezone

import jwt
import pytest

from app.core.config import get_settings
from tests.conftest import PASSWORD

BASE = "/api/v1/admin"


def course_id(client, headers, code):
    return next(c["id"] for c in client.get(f"{BASE}/courses", headers=headers).json()["data"] if c["code"] == code)


def test_login_and_profile(client, admin):
    me = client.get(f"{BASE}/me", headers=admin).json()["data"]
    assert me["email"] == "admin@syncx.example" and "hashed_password" not in me
    assert me["created_at"].endswith(("Z", "+00:00"))


@pytest.mark.parametrize("email,password", [("admin@syncx.example", "wrong-password"),
                                            ("nobody@syncx.example", PASSWORD)])
def test_bad_login(client, email, password):
    response = client.post(f"{BASE}/auth/login", json={"email": email, "password": password})
    assert response.status_code == 401 and response.json()["error"]["code"] == "invalid_credentials"


def test_validation_errors_do_not_echo_password(client):
    response = client.post(f"{BASE}/auth/login", json={"email": "bad", "password": "s3cret-value"})
    assert response.status_code == 422 and "s3cret-value" not in response.text


@pytest.mark.parametrize("path", ["me", "institute", "courses", "batches", "faqs", "knowledge",
                                  "chat-sessions", "stats"])
def test_admin_routes_require_token(client, path):
    assert client.get(f"{BASE}/{path}").status_code == 401
    assert client.get(f"{BASE}/{path}", headers={"Authorization": "Bearer junk"}).status_code == 401


def test_expired_and_forged_tokens(client):
    now = datetime.now(timezone.utc)
    claims = {"sub": "1", "institute_id": 1, "exp": now - timedelta(minutes=1)}
    expired = jwt.encode(claims, get_settings().jwt_secret, algorithm="HS256")
    forged = jwt.encode({**claims, "exp": now + timedelta(hours=1)}, "z" * 40, algorithm="HS256")
    for token in (expired, forged):
        assert client.get(f"{BASE}/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_viewer_is_read_only(client, viewer):
    assert client.get(f"{BASE}/courses", headers=viewer).status_code == 200
    assert client.post(f"{BASE}/courses", headers=viewer, json={"code": "A", "name": "A"}).status_code == 403
    assert client.patch(f"{BASE}/institute", headers=viewer, json={"phone": "1"}).status_code == 403


def test_course_batch_crud_and_bot_uses_changes(client, admin, ask):
    created = client.post(f"{BASE}/courses", headers=admin, json={
        "code": "NEW-1", "name": "Graphic Design", "fee_monthly": 4500, "duration_months": 2,
        "aliases": ["graphic design"]})
    assert created.status_code == 201
    cid = created.json()["data"]["id"]
    batch = client.post(f"{BASE}/batches", headers=admin, json={
        "course_id": cid, "name": "GD-1", "days": "Sat, Sun", "start_time": "10:00", "end_time": "12:00",
        "start_date": "2027-03-06"})
    assert batch.status_code == 201
    assert "PKR 4,500" in ask("graphic design fee")["answer"]
    assert "6 March 2027" in ask("when does graphic design start")["answer"]
    bid = batch.json()["data"]["id"]
    client.patch(f"{BASE}/batches/{bid}", headers=admin, json={"start_date": "2027-04-10"})
    assert "10 April 2027" in ask("when does graphic design start")["answer"]
    client.patch(f"{BASE}/batches/{bid}", headers=admin, json={"status": "cancelled"})
    assert "GD-1" not in ask("graphic design timing")["answer"]
    assert client.delete(f"{BASE}/courses/{cid}", headers=admin).status_code == 204
    assert client.get(f"{BASE}/batches?course_id={cid}", headers=admin).json()["data"] == []


def test_fee_update_deactivates_stale_faq(client, admin, ask):
    cid = course_id(client, admin, "CMP-PY")
    response = client.patch(f"{BASE}/courses/{cid}", headers=admin,
                            json={"fee_monthly": 5200, "total_estimated_cost": 21600})
    assert response.status_code == 200 and any("deactivated" in w for w in response.json()["warnings"])
    assert "PKR 5,200" in ask("python fee")["answer"]
    faqs = client.get("/api/v1/institutes/demo-coaching/faqs?limit=200").json()["data"]
    assert not any("CMP-PY (Basic Programming" in f["answer"] for f in faqs)


def test_unpublished_fee_is_not_zero(client, admin, ask):
    cid = course_id(client, admin, "CMP-PY")
    client.patch(f"{BASE}/courses/{cid}", headers=admin, json={"fee_monthly": None})
    body = ask("python fee")
    assert body["requires_human_support"] and "PKR 0" not in body["answer"]


def test_faq_and_knowledge_crud(client, admin, ask):
    faq = client.post(f"{BASE}/faqs", headers=admin, json={
        "question": "Is there a prayer room?", "answer": "Yes, on the ground floor."}).json()["data"]
    assert ask("is there a prayer room")["answer"] == "Yes, on the ground floor."
    client.patch(f"{BASE}/faqs/{faq['id']}", headers=admin, json={"answer": "Yes, first floor."})
    assert ask("is there a prayer room")["answer"] == "Yes, first floor."
    assert client.delete(f"{BASE}/faqs/{faq['id']}", headers=admin).status_code == 204
    assert ask("is there a prayer room")["matched_category"] == "fallback"

    entry = client.post(f"{BASE}/knowledge", headers=admin, json={
        "title": "Parking", "content": "Motorbike parking is behind the building."}).json()["data"]
    assert "behind the building" in ask("motorbike parking")["answer"]
    assert client.patch(f"{BASE}/knowledge/{entry['id']}", headers=admin,
                        json={"title": "Bike parking"}).status_code == 200
    assert client.delete(f"{BASE}/knowledge/{entry['id']}", headers=admin).status_code == 204


def test_institute_update(client, admin, ask):
    assert client.patch(f"{BASE}/institute", headers=admin, json={"phone": "+92 311 1111111"}).status_code == 200
    assert "+92 311 1111111" in ask("phone number")["answer"]


@pytest.mark.parametrize("body", [{"name": None}, {"fee_monthly": -5}, {"institute_id": 2}])
def test_bad_course_updates(client, admin, body):
    cid = course_id(client, admin, "CMP-PY")
    assert client.patch(f"{BASE}/courses/{cid}", headers=admin, json=body).status_code == 422


def test_duplicate_code_conflicts(client, admin):
    assert client.post(f"{BASE}/courses", headers=admin, json={"code": "CMP-PY", "name": "Dup"}).status_code == 409


def test_cross_institute_access_is_impossible(client, admin, other_admin, ask):
    sid = ask("python fee")["session_id"]
    mine = {name: client.get(f"{BASE}/{name}", headers=admin).json()["data"][0]["id"]
            for name in ("courses", "batches", "faqs", "knowledge", "chat-sessions")}
    for name, row_id in mine.items():
        url = f"{BASE}/{name}/{row_id}"
        if name != "chat-sessions":
            assert client.patch(url, headers=other_admin, json={}).status_code == 404, name
            assert client.delete(url, headers=other_admin).status_code == 404, name
    assert client.get(f"{BASE}/courses/{mine['courses']}", headers=other_admin).status_code == 404
    assert client.get(f"{BASE}/chat-sessions/{mine['chat-sessions']}", headers=other_admin).status_code == 404
    assert client.get(f"{BASE}/chat-sessions", headers=other_admin).json()["data"] == []
    assert client.get(f"{BASE}/stats", headers=other_admin).json()["data"]["total_messages"] == 0
    assert [c["code"] for c in client.get(f"{BASE}/courses", headers=other_admin).json()["data"]] == ["ART-1"]
    assert client.post(f"{BASE}/batches", headers=other_admin, json={
        "course_id": mine["courses"], "name": "x", "days": "Mon", "start_time": "01:00",
        "end_time": "02:00"}).status_code == 404
    assert client.post(f"{BASE}/faqs", headers=other_admin, json={
        "question": "abc?", "answer": "x", "course_id": mine["courses"]}).status_code == 404
    assert sid


def test_sessions_and_stats(client, admin, ask):
    sid = ask("python fee")["session_id"]
    ask("what is the capital of France", sid)
    sessions = client.get(f"{BASE}/chat-sessions", headers=admin).json()["data"]
    assert sessions[0]["message_count"] == 2
    detail = client.get(f"{BASE}/chat-sessions/{sessions[0]['id']}", headers=admin).json()["data"]
    assert detail["session_id"] == sid and len(detail["messages"]) == 2
    stats = client.get(f"{BASE}/stats", headers=admin).json()["data"]
    assert stats["total_messages"] == 2 and stats["fallback_count"] == 1
    assert stats["recent_unanswered"] == ["what is the capital of France"]


def test_login_rate_limit(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "login_rate_limit_per_minute", 3)
    body = {"email": "admin@syncx.example", "password": "wrong-password"}
    assert [client.post(f"{BASE}/auth/login", json=body).status_code for _ in range(4)] == [401, 401, 401, 429]
