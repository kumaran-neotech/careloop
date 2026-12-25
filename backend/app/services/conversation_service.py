import json
import re
from datetime import datetime, timezone
from uuid import uuid4

from backend.app.db.database import ConversationRepository
from backend.app.services.sarvam_service import SarvamService

SYSTEM_PROMPT = """You are CareLoop, a supportive healthcare conversation assistant.
Be empathetic, concise, and easy to understand. Treat the patient's words respectfully.
Never diagnose diseases. Never prescribe, stop, or modify medication.
Do not invent medical information. Ask a brief clarification when information is missing.
If the patient reports potentially urgent symptoms, advise seeking prompt human medical
review and flag the conversation for a human reviewer. Your output is unverified
information, not a medical diagnosis."""

URGENT_PATTERNS = (
    r"\bchest pain\b", r"\bdifficulty breathing\b", r"\btrouble breathing\b",
    r"\bshortness of breath\b", r"\bunconscious\b", r"\bpassed out\b",
    r"\bsevere bleeding\b", r"\bstroke symptoms?\b", r"\bface drooping\b",
    r"\bsuicid(?:al|e)\b", r"\bself[- ]harm\b",
)


def extract_reported_information(message: str) -> dict:
    lowered = message.lower()
    duration = re.search(
        r"(?:for|since)\s+(\d+\s+(?:days?|weeks?|months?|hours?))",
        lowered,
    )
    adherence = re.search(r"\b(missed|skip(?:ped)?|took|taking)\b.{0,50}\b(medication|medicine|dose|tablet)\b", lowered)
    severity = re.search(r"\b(mild|moderate|severe|worst|very painful|10/10|[0-9]/10)\b", lowered)
    concerns = re.search(r"(?:worried|concerned|afraid|scared)\s+(?:about|that)?\s*(.*?)(?:[.!?]|$)", message, re.I)
    symptoms = re.search(r"(?:symptom(?:s)?|have|experiencing|feeling)\s*[:]?\s*(.*?)(?:\s+for\s+\d+\s+\w+|[.!?]|$)", message, re.I)
    return {
        "symptoms": symptoms.group(1).strip() if symptoms else [],
        "symptom_duration": duration.group(1) if duration else None,
        "medication_adherence_report": adherence.group(0).strip() if adherence else None,
        "patient_concerns": concerns.group(1).strip() if concerns else None,
        "severity_as_reported": severity.group(1) if severity else None,
        "missing_information": ["duration"] if symptoms and not duration else [],
    }


def is_urgent(message: str) -> bool:
    return any(re.search(pattern, message, re.I) for pattern in URGENT_PATTERNS)


class ConversationService:
    def __init__(self, repository: ConversationRepository, ai_service: SarvamService) -> None:
        self.repository = repository
        self.ai_service = ai_service

    def create(self) -> dict:
        now = datetime.now(timezone.utc).isoformat()
        return self.repository.create_conversation(str(uuid4()), now)

    def get(self, conversation_id: str) -> dict | None:
        return self.repository.get_conversation(conversation_id)

    def messages(self, conversation_id: str) -> list[dict]:
        return self.repository.list_messages(conversation_id)

    def add_user_message(self, conversation_id: str, message: str) -> dict:
        history = self.repository.list_messages(conversation_id)
        extracted = extract_reported_information(message)
        urgent = is_urgent(message)
        prompt_messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        prompt_messages.extend({"role": item["role"], "content": item["content"]} for item in history)
        prompt_messages.append({"role": "user", "content": message})
        reply = self.ai_service.complete_messages(prompt_messages)
        now = datetime.now(timezone.utc).isoformat()
        self.repository.add_message({
            "id": str(uuid4()), "conversation_id": conversation_id, "role": "user",
            "content": message, "created_at": now,
            "extracted_json": json.dumps(extracted), "urgent_review": urgent,
        })
        assistant = {
            "id": str(uuid4()), "conversation_id": conversation_id, "role": "assistant",
            "content": reply, "created_at": datetime.now(timezone.utc).isoformat(),
            "urgent_review": urgent,
        }
        self.repository.add_message(assistant)
        return {"reply": reply, "extracted": extracted, "urgent_review": urgent}
