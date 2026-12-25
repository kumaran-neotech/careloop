from fastapi import FastAPI

from backend.app.api.routes.chat import router as chat_router
from backend.app.api.routes.conversations import router as conversations_router
from backend.app.api.routes.voice import router as voice_router
from backend.app.api.routes.health import router as health_router

app = FastAPI(title="CareLoop API", version="0.1.0")
app.include_router(health_router)
app.include_router(chat_router, prefix="/api/v1")
app.include_router(conversations_router, prefix="/api/v1")
app.include_router(voice_router, prefix="/api/v1")
