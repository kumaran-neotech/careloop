from datetime import datetime

from pydantic import BaseModel, Field


class ConversationResponse(BaseModel):
    id: str
    created_at: datetime


class ConversationMessageRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)


class ConversationMessage(BaseModel):
    id: str
    conversation_id: str
    role: str
    content: str
    created_at: datetime
    urgent_review: bool = False


class ExtractedInformation(BaseModel):
    symptoms: str | list = []
    symptom_duration: str | None = None
    medication_adherence_report: str | None = None
    patient_concerns: str | None = None
    severity_as_reported: str | None = None
    missing_information: list[str] = []


class ConversationMessageResponse(BaseModel):
    reply: str
    extracted: ExtractedInformation
    urgent_review: bool
