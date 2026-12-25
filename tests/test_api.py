from fastapi.testclient import TestClient

from backend.app.api.routes import chat as chat_route
from backend.app.main import app

client = TestClient(app)


def test_health_endpoint() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_chat_endpoint_with_mocked_sarvam(monkeypatch) -> None:
    monkeypatch.setattr(chat_route.service, "complete", lambda message: f"Echo: {message}")

    response = client.post("/api/v1/chat", json={"message": "Hello CareLoop"})

    assert response.status_code == 200
    assert response.json() == {"reply": "Echo: Hello CareLoop"}


def test_chat_endpoint_validates_empty_message() -> None:
    response = client.post("/api/v1/chat", json={"message": ""})
    assert response.status_code == 422
