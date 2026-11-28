"""API v1 router aggregating modular endpoints."""

from fastapi import APIRouter

from app.api.v1 import (
    annotations,
    dashboard,
    events,
    health,
    instructor,
    knowledge,
    licensing,
    phases,
    simulation,
    videos,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(dashboard.router)
api_router.include_router(licensing.router)
api_router.include_router(videos.router)
api_router.include_router(events.router)
api_router.include_router(phases.router)
api_router.include_router(knowledge.router)
api_router.include_router(instructor.router)
api_router.include_router(annotations.router)
api_router.include_router(simulation.router)
