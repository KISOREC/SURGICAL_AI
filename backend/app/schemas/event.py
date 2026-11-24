"""Pydantic schemas for extracted frames, processing requests, and structured surgical events."""

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class ExtractedFrameRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    video_id: str
    frame_index: int
    timestamp_seconds: float
    width: Optional[int] = None
    height: Optional[int] = None
    image_url: str
    created_at: datetime


class ExtractedFrameListResponse(BaseModel):
    items: list[ExtractedFrameRead]
    total: int


class PhasePayload(BaseModel):
    label: str
    confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)


class SurgicalEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    video_id: str
    session_id: str
    timestamp: float
    duration_seconds: Optional[float] = None
    event_type: str
    procedure: str
    phase: Optional[PhasePayload] = None
    observations: list[Any] = Field(default_factory=list)
    anatomy: list[Any] = Field(default_factory=list)
    instruments: list[Any] = Field(default_factory=list)
    annotations: list[Any] = Field(default_factory=list)
    educational_explanation: Optional[str] = None
    references: list[Any] = Field(default_factory=list)
    evidence: Optional[dict[str, Any]] = None
    model_name: str
    model_version: str
    verification_status: str
    created_at: datetime


class SurgicalEventListResponse(BaseModel):
    items: list[SurgicalEventRead]
    total: int


class SurgicalEventCreate(BaseModel):
    """Create a timestamped student bookmark or educator note on the timeline."""

    timestamp: float = Field(..., ge=0.0)
    duration_seconds: Optional[float] = Field(default=None, ge=0.0)
    event_type: str = Field(default="study_note", min_length=1, max_length=80)
    title: Optional[str] = Field(default=None, max_length=200)
    note: str = Field(..., min_length=1, max_length=2000)
    verification_status: str = Field(default="user_note", max_length=40)


class VideoProcessRequest(BaseModel):
    interval_seconds: float = Field(default=2.0, gt=0.1, le=60.0)
    max_frames: int = Field(default=60, ge=1, le=300)


class VideoProcessResponse(BaseModel):
    video_id: str
    status: str
    duration_seconds: Optional[float] = None
    fps: Optional[float] = None
    width: Optional[int] = None
    height: Optional[int] = None
    codec: Optional[str] = None
    thumbnail_url: Optional[str] = None
    extracted_frames_count: int
    events_created_count: int
