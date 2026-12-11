from fastapi.testclient import TestClient

from integra.main import create_app


def test_healthz_ok_without_db():
    client = TestClient(create_app(testing=True))
    r = client.get("/healthz")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}
    assert r.headers["x-content-type-options"] == "nosniff"
    assert "default-src" in r.headers["content-security-policy"]


def test_unknown_route_uses_problem_json():
    client = TestClient(create_app(testing=True))
    r = client.get("/api/v1/nao-existe")
    assert r.status_code == 404
    assert r.headers["content-type"].startswith("application/problem+json")
    body = r.json()
    assert body["status"] == 404 and body["code"] == "not_found"
