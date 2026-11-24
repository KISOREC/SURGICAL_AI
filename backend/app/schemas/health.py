"""Pydantic schemas for health checks."""

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    app_name: str
    version: str
    environment: str
    database_status: str
    storage_writable: bool
    ffmpeg_available: bool
    educational_disclaimer: str
