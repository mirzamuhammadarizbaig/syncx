from app.core.config import get_settings


def test_institute(client):
    data = client.get("/api/v1/institutes/demo-coaching").json()["data"]
    assert data["name"] == "SYNCX Coaching Centre" and "id" not in data


def test_courses(client):
    data = client.get("/api/v1/institutes/demo-coaching/courses").json()["data"]
    assert len(data) == 26
    python = next(c for c in data if c["code"] == "CMP-PY")
    assert python["fee_monthly"] == 5000 and len(python["batches"]) == 3


def test_faqs_and_pagination(client):
    body = client.get("/api/v1/institutes/demo-coaching/faqs?limit=5").json()
    assert len(body["data"]) == 5 and body["meta"]["total"] == 81


def test_unknown_institute(client):
    response = client.get("/api/v1/institutes/nope")
    assert response.status_code == 404
    assert response.json() == {"success": False, "error": {"code": "not_found", "message": "Institute not found"}}


def test_cors(client):
    preflight = {"Origin": "http://frontend.test", "Access-Control-Request-Method": "POST",
                 "Access-Control-Request-Headers": "content-type"}
    assert client.options("/api/v1/chat", headers=preflight).headers["access-control-allow-origin"] == \
        "http://frontend.test"
    bad = client.options("/api/v1/chat", headers={**preflight, "Origin": "http://evil.test"})
    assert "access-control-allow-origin" not in bad.headers


def test_chat_rate_limit(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "chat_rate_limit_per_minute", 2)
    body = {"institute_slug": "demo-coaching", "message": "hi"}
    codes = [client.post("/api/v1/chat", json=body).status_code for _ in range(3)]
    assert codes == [200, 200, 429]


def test_unhandled_errors_are_safe(client, monkeypatch):
    def boom(*_args, **_kwargs):
        raise RuntimeError("postgresql://user:secret@host/db")
    monkeypatch.setattr("app.api.v1.public.handle_message", boom)
    response = client.post("/api/v1/chat", json={"institute_slug": "demo-coaching", "message": "hi"},
                           headers={"Origin": "http://frontend.test"})
    assert response.status_code == 500 and "secret" not in response.text
    assert response.headers["access-control-allow-origin"] == "http://frontend.test"
