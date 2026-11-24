"""Pydantic schemas for surgical video ingestion and playback."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class VideoRead(BaseModel):
    """Public representation of a stored surgical video."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    procedure_type: str
    description: Optional[str] = None
    source_type: str
    original_filename: str
    content_type: str
    file_size_bytes: int
    duration_seconds: Optional[float] = None
    fps: Optional[float] = None
    width: Optional[int] = None
    height: Optional[int] = None
    codec: Optional[str] = None
    frame_count: int = 0
    thumbnail_url: Optional[str] = None
    status: str
    created_at: datetime
    updated_at: datetime
    stream_url: str


class VideoListResponse(BaseModel):
    items: list[VideoRead]
    total: int


class VideoMetadataUpdate(BaseModel):
    """Allows updating lesson title/description or container metadata probed by browser/FFmpeg."""

    title: Optional[str] = Field(default=None, min_length=1, max_length=255)
    procedure_type: Optional[str] = Field(default=None, min_length=1, max_length=120)
    description: Optional[str] = Field(default=None, max_length=4000)
    duration_seconds: Optional[float] = Field(default=None, gt=0)
    fps: Optional[float] = Field(default=None, gt=0)
    width: Optional[int] = Field(default=None, gt=0)
    height: Optional[int] = Field(default=None, gt=0)
