from fastapi import APIRouter, HTTPException, status

from backend.app.core.config import DATABASE_PATH
from backend.app.db.database import ConversationRepository
from backend.app.schemas.conversation import (
    ConversationMessage, ConversationMessageRequest, ConversationMessageResponse,
    ConversationResponse,
)
from backend.app.services.conversation_service import ConversationService
from backend.app.services.sarvam_service import SarvamService

router = APIRouter(prefix="/conversations", tags=["conversations"])
repository = ConversationRepository(DATABASE_PATH)
conversation_service = ConversationService(repository, SarvamService())


def _require_conversation(conversation_id: str) -> None:
    if conversation_service.get(conversation_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")


@router.post("", response_model=ConversationResponse, status_code=status.HTTP_201_CREATED)
def create_conversation() -> dict:
    return conversation_service.create()


@router.post("/{conversation_id}/messages", response_model=ConversationMessageResponse)
def add_message(conversation_id: str, request: ConversationMessageRequest) -> dict:
    _require_conversation(conversation_id)
    try:
        return conversation_service.add_user_message(conversation_id, request.message)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="The AI service could not complete the request.") from exc


@router.get("/{conversation_id}", response_model=ConversationResponse)
def get_conversation(conversation_id: str) -> dict:
    _require_conversation(conversation_id)
    return conversation_service.get(conversation_id)


@router.get("/{conversation_id}/messages", response_model=list[ConversationMessage])
def get_messages(conversation_id: str) -> list[dict]:
    _require_conversation(conversation_id)
    return conversation_service.messages(conversation_id)
