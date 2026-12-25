from uuid import uuid4

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status
from fastapi.responses import Response

from backend.app.api.routes.conversations import conversation_service
from backend.app.services.speech_service import SpeechService, VoiceInputError
from backend.app.services.tts_service import TTSService

router = APIRouter(prefix="/voice", tags=["voice"])
speech_service = SpeechService()
tts_service = TTSService()
audio_cache: dict[str, bytes] = {}


@router.post("/check-in")
async def voice_check_in(
    audio: UploadFile = File(...),
    conversation_id: str | None = Form(default=None),
    language_code: str = Form(default="en-IN"),
) -> dict:
    if conversation_id is None:
        conversation_id = conversation_service.create()["id"]
    elif conversation_service.get(conversation_id) is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    try:
        transcript = await speech_service.transcribe(audio, language_code)
        result = conversation_service.add_user_message(conversation_id, transcript)
        spoken_audio = tts_service.synthesize(result["reply"], language_code)
    except VoiceInputError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Voice check-in could not be completed.") from exc
    audio_id = str(uuid4())
    audio_cache[audio_id] = spoken_audio
    return {
        "conversation_id": conversation_id,
        "transcript": transcript,
        "assistant_response": result["reply"],
        "urgent_review": result["urgent_review"],
        "extracted": result["extracted"],
        "audio_url": f"/api/v1/voice/audio/{audio_id}",
        "audio_content_type": "audio/mpeg",
    }


@router.get("/audio/{audio_id}")
def get_audio(audio_id: str) -> Response:
    audio = audio_cache.get(audio_id)
    if audio is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Audio not found.")
    return Response(content=audio, media_type="audio/mpeg")
