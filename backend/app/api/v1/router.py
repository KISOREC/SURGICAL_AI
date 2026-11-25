"""API v1 router aggregating modular endpoints."""

from fastapi import APIRouter

from app.api.v1 import events, health, phases, videos

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(videos.router)
api_router.include_router(events.router)
api_router.include_router(phases.router)
