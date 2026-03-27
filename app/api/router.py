from fastapi import APIRouter

from app.api.routes import emails, health, whitelist

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(emails.router, prefix="/emails", tags=["emails"])
api_router.include_router(whitelist.router, prefix="/whitelist", tags=["whitelist"])
