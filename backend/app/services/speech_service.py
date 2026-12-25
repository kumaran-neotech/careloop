import io
import wave

from fastapi import UploadFile
from mutagen import File as MutagenFile
from sarvamai import SarvamAI

from backend.app.core.config import MAX_VOICE_DURATION_SECONDS, MAX_VOICE_UPLOAD_BYTES
from backend.app.core.config import SARVAM_API_KEY


class VoiceInputError(ValueError):
    pass


class SpeechService:
    ALLOWED_TYPES = {"audio/wav", "audio/x-wav", "audio/mpeg", "audio/mp3", "audio/mp4", "audio/x-m4a"}
    ALLOWED_EXTENSIONS = {".wav", ".mp3", ".m4a"}

    def __init__(self, client: SarvamAI | None = None) -> None:
        self.client = client

    def _get_client(self) -> SarvamAI:
        if self.client is None:
            if not SARVAM_API_KEY:
                raise VoiceInputError("SARVAM_API_KEY is not configured.")
            self.client = SarvamAI(api_subscription_key=SARVAM_API_KEY)
        return self.client

    async def transcribe(self, audio: UploadFile, language_code: str) -> str:
        if language_code not in {"ta-IN", "en-IN"}:
            raise VoiceInputError("Unsupported language. Use ta-IN or en-IN.")
        extension = "." + (audio.filename or "").rsplit(".", 1)[-1].lower() if "." in (audio.filename or "") else ""
        if audio.content_type not in self.ALLOWED_TYPES or extension not in self.ALLOWED_EXTENSIONS:
            raise VoiceInputError("Unsupported audio format. Use WAV, MP3, or M4A.")
        content = await audio.read(MAX_VOICE_UPLOAD_BYTES + 1)
        if len(content) > MAX_VOICE_UPLOAD_BYTES:
            raise VoiceInputError("Audio file exceeds the 10 MB upload limit.")
        self._validate_duration(content, extension)
        try:
            response = self._get_client().speech_to_text.transcribe(
                file=(audio.filename, io.BytesIO(content), audio.content_type),
                model="saaras:v4",
                language_code=language_code,
                mode="transcribe",
            )
            transcript = getattr(response, "transcript", "") or ""
            if not transcript.strip():
                raise VoiceInputError("Speech recognition returned no transcript.")
            return transcript.strip()
        except VoiceInputError:
            raise
        except Exception as exc:
            raise RuntimeError("Speech recognition failed.") from exc

    @staticmethod
    def _validate_duration(content: bytes, extension: str) -> None:
        try:
            if extension == ".wav":
                with wave.open(io.BytesIO(content)) as wav_file:
                    duration = wav_file.getnframes() / float(wav_file.getframerate())
            else:
                metadata = MutagenFile(io.BytesIO(content))
                duration = float(metadata.info.length) if metadata and metadata.info else 0
        except (wave.Error, AttributeError, TypeError, ValueError) as exc:
            raise VoiceInputError("Invalid audio file.") from exc
        if not duration:
            raise VoiceInputError("Audio duration could not be determined.")
        if duration > MAX_VOICE_DURATION_SECONDS:
            raise VoiceInputError("Audio exceeds the 30 second duration limit.")
