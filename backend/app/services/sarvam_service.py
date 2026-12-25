from sarvamai import SarvamAI

from backend.app.core.config import SARVAM_API_KEY, SARVAM_MODEL


class SarvamService:
    def __init__(self) -> None:
        self.client = None

    def _get_client(self) -> SarvamAI:
        if self.client is None:
            if not SARVAM_API_KEY:
                raise ValueError("SARVAM_API_KEY is not configured.")
            self.client = SarvamAI(api_subscription_key=SARVAM_API_KEY)
        return self.client

    def complete(self, message: str) -> str:
        return self.complete_messages([{"role": "user", "content": message}])

    def complete_messages(self, messages: list[dict]) -> str:
        response = self._get_client().chat.completions(
            model=SARVAM_MODEL,
            messages=messages,
        )
        return response.choices[0].message.content or ""
