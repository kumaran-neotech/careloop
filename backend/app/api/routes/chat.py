from fastapi import APIRouter, HTTPException, status

from backend.app.schemas.chat import ChatRequest, ChatResponse
from backend.app.services.sarvam_service import SarvamService

router = APIRouter()
service = SarvamService()


@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    try:
        reply = service.complete(request.message)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The AI service could not complete the request.",
        ) from exc
    return ChatResponse(reply=reply)
