from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_api_health_ok():
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["service"] == "gatepass-api"


def test_health_alias_ok():
    assert client.get("/health").json()["status"] == "ok"
