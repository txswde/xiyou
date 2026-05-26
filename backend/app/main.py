from fastapi import FastAPI

from backend.app.api.admin import router as admin_router
from backend.app.api.chat import router as chat_router
from backend.app.api.health import router as health_router
from backend.app.api.knowledge import router as knowledge_router
from backend.app.api.procedures import router as procedures_router
from backend.app.api.search import router as search_router
from backend.app.core.config import settings

app = FastAPI(title=settings.app_name)

app.include_router(health_router)
app.include_router(admin_router)
app.include_router(search_router)
app.include_router(chat_router)
app.include_router(knowledge_router)
app.include_router(procedures_router)
