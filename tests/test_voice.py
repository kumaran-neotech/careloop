import io
import wave
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.app.api.routes import conversations as conversation_route
from backend.app.api.routes import voice as voice_route
from backend.app.db.database import ConversationRepository
from backend.app.main import app
from backend.app.services.speech_service import SpeechService


class FakeSpeech:
    async def transcribe(self, audio, language_code):
        return "I have chest pain for 2 days" if language_code == "ta-IN" else "I missed my medication"


class FakeTTS:
    def synthesize(self, text, language_code):
        return b"fake mp3 audio"


client = TestClient(app)


def wav_bytes(seconds: int = 1) -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(16000)
        audio.writeframes(b"\x00\x00" * 16000 * seconds)
    return buffer.getvalue()


@pytest.fixture(autouse=True)
def isolated_voice_services(tmp_path: Path, monkeypatch) -> None:
    conversation_route.conversation_service.repository = ConversationRepository(tmp_path / "voice.db")
    monkeypatch.setattr(voice_route, "speech_service", FakeSpeech())
    monkeypatch.setattr(voice_route, "tts_service", FakeTTS())


def post_voice(language: str = "en-IN", content: bytes | None = None):
    return client.post(
        "/api/v1/voice/check-in",
        data={"language_code": language},
        files={"audio": ("checkin.wav", content or wav_bytes(), "audio/wav")},
    )


def test_successful_tamil_voice_check_in() -> None:
    response = post_voice("ta-IN")
    assert response.status_code == 200
    assert response.json()["transcript"] == "I have chest pain for 2 days"
    assert response.json()["urgent_review"] is True
    assert response.json()["audio_content_type"] == "audio/mpeg"


def test_successful_english_voice_check_in_and_new_conversation() -> None:
    response = post_voice("en-IN")
    assert response.status_code == 200
    assert response.json()["conversation_id"]
    assert response.json()["transcript"] == "I missed my medication"


def test_existing_conversation_reuse_and_history() -> None:
    conversation_id = client.post("/api/v1/conversations").json()["id"]
    response = client.post(
        "/api/v1/voice/check-in",
        data={"language_code": "en-IN", "conversation_id": conversation_id},
        files={"audio": ("checkin.wav", wav_bytes(), "audio/wav")},
    )
    assert response.status_code == 200
    assert response.json()["conversation_id"] == conversation_id
    history = client.get(f"/api/v1/conversations/{conversation_id}/messages")
    assert history.status_code == 200
    assert len(history.json()) == 2


def test_invalid_audio_format() -> None:
    voice_route.speech_service = SpeechService()
    response = client.post(
        "/api/v1/voice/check-in",
        data={"language_code": "en-IN"},
        files={"audio": ("checkin.txt", b"not audio", "text/plain")},
    )
    assert response.status_code == 400


def test_unsupported_language() -> None:
    voice_route.speech_service = SpeechService()
    response = post_voice("hi-IN")
    assert response.status_code == 400


def test_audio_duration_limit() -> None:
    voice_route.speech_service = SpeechService()
    response = post_voice(content=wav_bytes(31))
    assert response.status_code == 400
    assert "30 second" in response.json()["detail"]


def test_audio_upload_size_limit() -> None:
    voice_route.speech_service = SpeechService()
    response = post_voice(content=b"0" * (10 * 1024 * 1024 + 1))
    assert response.status_code == 400


def test_stt_failure(monkeypatch) -> None:
    async def fail(*args, **kwargs):
        raise RuntimeError("safe failure")
    monkeypatch.setattr(voice_route.speech_service, "transcribe", fail)
    assert post_voice().status_code == 502


def test_conversation_failure(monkeypatch) -> None:
    def fail(*args, **kwargs):
        raise RuntimeError("safe failure")
    monkeypatch.setattr(conversation_route.conversation_service, "add_user_message", fail)
    assert post_voice().status_code == 502


def test_tts_failure(monkeypatch) -> None:
    def fail(*args, **kwargs):
        raise RuntimeError("safe failure")
    monkeypatch.setattr(voice_route.tts_service, "synthesize", fail)
    assert post_voice().status_code == 502
