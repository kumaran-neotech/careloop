from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from backend.app.api.routes import conversations as conversation_route
from backend.app.db.database import ConversationRepository
from backend.app.main import app


class FakeAI:
    def complete_messages(self, messages: list[dict]) -> str:
        return "Thanks for sharing that. A care team member can help review it."


client = TestClient(app)


@pytest.fixture(autouse=True)
def isolated_repository(tmp_path: Path) -> None:
    conversation_route.conversation_service.repository = ConversationRepository(tmp_path / "test.db")
    conversation_route.conversation_service.ai_service = FakeAI()


def test_create_conversation() -> None:
    response = client.post("/api/v1/conversations")
    assert response.status_code == 201
    assert response.json()["id"]


def test_submit_message_and_retrieve_history() -> None:
    created = client.post("/api/v1/conversations").json()
    conversation_id = created["id"]

    response = client.post(
        f"/api/v1/conversations/{conversation_id}/messages",
        json={"message": "I have chest pain for 2 days and I am worried."},
    )
    assert response.status_code == 200
    assert response.json()["urgent_review"] is True
    assert response.json()["extracted"]["symptom_duration"] == "2 days"

    history = client.get(f"/api/v1/conversations/{conversation_id}/messages")
    assert history.status_code == 200
    assert [item["role"] for item in history.json()] == ["user", "assistant"]


def test_invalid_conversation_id() -> None:
    response = client.get("/api/v1/conversations/not-a-real-id/messages")
    assert response.status_code == 404


def test_message_validation() -> None:
    created = client.post("/api/v1/conversations").json()
    response = client.post(
        f"/api/v1/conversations/{created['id']}/messages",
        json={"message": ""},
    )
    assert response.status_code == 422
