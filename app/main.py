from fastapi import FastAPI

from app.api.router import api_router
from app.core.config import settings


def create_application() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description="Scalable email organizer foundation with FastAPI, IMAP and regex.",
    )
    app.include_router(api_router, prefix="/api")
    return app


app = create_application()
