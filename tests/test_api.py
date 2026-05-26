from fastapi.testclient import TestClient

from backend.app.main import app


def test_health() -> None:
    client = TestClient(app)
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_procedures_available() -> None:
    client = TestClient(app)
    response = client.get("/api/procedures")

    assert response.status_code == 200
    assert len(response.json()) >= 5


def test_check_freshness_available() -> None:
    client = TestClient(app)
    response = client.post("/api/admin/check-freshness")

    assert response.status_code == 200
    assert "total" in response.json()
