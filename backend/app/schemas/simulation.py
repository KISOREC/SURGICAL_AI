"""Pydantic schemas for live simulation sessions, decoupled frame sampling, Q&A, and recording."""

from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.instructor import KnowledgeReference

SessionStatus = Literal["created", "active", "paused", "completed"]


class SimulationStatusOverview(BaseModel):
    instrument_adapter: dict[str, Any]
    aruco_available: bool
    aruco_dictionary: str
    frame_drop_policy: str
    default_sampling_fps: float
    max_sampling_fps: float
    educational_disclaimer: str


class SimulationSessionCreate(BaseModel):
    title: str = Field(
        default="Laparoscopic Simulation Practice", min_length=1, max_length=255
    )
    procedure_type: str = Field(default="laparoscopic_cholecystectomy", max_length=120)
    camera_label: Optional[str] = Field(default=None, max_length=255)
    sampling_fps: float = Field(default=1.5, ge=0.5, le=5.0)
    aruco_enabled: bool = False
    notes: Optional[str] = Field(default=None, max_length=2000)


class SimulationSessionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    procedure_type: str
    camera_label: Optional[str] = None
    status: SessionStatus
    sampling_fps: float
    aruco_enabled: bool
    drop_policy: str
    started_at: Optional[datetime] = None
    paused_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    elapsed_seconds: float
    frames_captured_count: int
    frames_processed_count: int
    frames_dropped_count: int
    last_processing_ms: Optional[float] = None
    recorded_video_id: Optional[str] = None
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class SimulationFrameRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    session_id: str
    frame_index: int
    timestamp_seconds: float
    width: Optional[int] = None
    height: Optional[int] = None
    processing_ms: float
    aruco_markers: list[dict[str, Any]] = Field(default_factory=list)
    instrument_status: str
    image_url: str
    created_at: datetime


class SimulationEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    session_id: str
    timestamp: float
    event_type: str
    procedure: str
    observations: list[dict[str, Any]] = Field(default_factory=list)
    instruments: list[dict[str, Any]] = Field(default_factory=list)
    educational_explanation: Optional[str] = None
    evidence: Optional[dict[str, Any]] = None
    model_name: str
    model_version: str
    verification_status: str
    created_at: datetime


class SimulationEvidenceSummary(BaseModel):
    frame_captured: list[str]
    frame_inspected: list[str]
    ai_predictions: list[str]
    educator_verified: list[str]


class SimulationSessionDetailResponse(BaseModel):
    session: SimulationSessionRead
    recent_frames: list[SimulationFrameRead]
    events: list[SimulationEventRead]
    evidence_summary: SimulationEvidenceSummary


class SimulationFrameIngestResponse(BaseModel):
    accepted: bool
    dropped: bool = False
    drop_reason: Optional[str] = None
    frame: Optional[SimulationFrameRead] = None
    session: SimulationSessionRead
    evidence_summary: SimulationEvidenceSummary


class SimulationNoteCreate(BaseModel):
    timestamp: float = Field(..., ge=0.0)
    title: Optional[str] = Field(default=None, max_length=200)
    note: str = Field(..., min_length=1, max_length=2000)


class SimulationQuestionRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=1000)
    timestamp: float = Field(default=0.0, ge=0.0)
    use_ollama: bool = True


class SimulationQuestionResponse(BaseModel):
    session_id: str
    timestamp: float
    question: str
    answer_summary: str
    frame_captured: list[str]
    frame_inspected: list[str]
    ai_predictions: list[str]
    educator_verified: list[str]
    established_medical_knowledge: list[str]
    uncertain_or_unverified: list[str]
    references: list[KnowledgeReference] = Field(default_factory=list)
    llm_provider: str
    educational_disclaimer: str


class SimulationRecordingUploadResponse(BaseModel):
    session: SimulationSessionRead
    video_id: str
    video_title: str
    lesson_url: str
