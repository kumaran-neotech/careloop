import base64

from sarvamai import SarvamAI

from backend.app.core.config import SARVAM_API_KEY


class TTSService:
    def __init__(self, client: SarvamAI | None = None) -> None:
        self.client = client

    def _get_client(self) -> SarvamAI:
        if self.client is None:
            if not SARVAM_API_KEY:
                raise ValueError("SARVAM_API_KEY is not configured.")
            self.client = SarvamAI(api_subscription_key=SARVAM_API_KEY)
        return self.client

    def synthesize(self, text: str, language_code: str) -> bytes:
        if not text or not text.strip():
            raise ValueError("Cannot generate speech for empty text.")
        if language_code not in {"ta-IN", "en-IN"}:
            raise ValueError("Unsupported language. Use ta-IN or en-IN.")
        try:
            response = self._get_client().text_to_speech.convert(
                text=text.strip(), language_code=language_code,
                speaker="kavitha" if language_code == "ta-IN" else "simran",
                model="bulbul:v4-flash", output_audio_codec="mp3",
            )
            encoded_audio = response.audios[0]
            if hasattr(encoded_audio, "audio"):
                encoded_audio = encoded_audio.audio
            audio = base64.b64decode(encoded_audio)
            if not audio:
                raise ValueError("Text-to-speech returned empty audio.")
            return audio
        except ValueError:
            raise
        except Exception as exc:
            raise RuntimeError("Text-to-speech failed.") from exc
