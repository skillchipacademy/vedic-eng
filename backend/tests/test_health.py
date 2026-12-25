from datetime import datetime

from app import __version__


def test_health_returns_ok(client):
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.is_json
    body = response.get_json()
    assert body["status"] == "ok"
    assert body["service"] == "Vedic Astro Test"
    assert body["version"] == __version__
    assert body["api_version"] == "v1"
    assert body["environment"] == "testing"
    assert datetime.fromisoformat(body["timestamp"]).tzinfo is not None


def test_health_sets_security_headers(client):
    response = client.get("/api/v1/health")

    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Cache-Control"] == "no-store"


def test_health_rejects_post_with_json_error(client):
    response = client.post("/api/v1/health")

    assert response.status_code == 405
    assert response.get_json()["error"]["code"] == "method_not_allowed"
    assert "GET" in response.headers["Allow"]
