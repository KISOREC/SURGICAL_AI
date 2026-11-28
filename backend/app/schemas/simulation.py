"""Pydantic schemas for live simulation sessions, decoupled frame sampling, narration sync, summary, Q&A, and recording."""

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
    max_retained_frames: int
    educational_disclaimer: str


class SimulationSessionCreate(BaseModel):
    title: str = Field(
        default="Laparoscopic Simulation Practice", min_length=1, max_length=255
    )
    procedure_type: str = Field(default="laparoscopic_cholecystectomy", max_length=120)
    simulation_type: str = Field(default="box_trainer", max_length=80)
    camera_label: Optional[str] = Field(default=None, max_length=255)
    sampling_fps: float = Field(default=1.5, ge=0.5, le=5.0)
    aruco_enabled: bool = False
    notes: Optional[str] = Field(default=None, max_length=2000)


class SimulationSessionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    procedure_type: str
    simulation_type: str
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


class SimulationNarrationCreate(BaseModel):
    curriculum_stage: Optional[str] = Field(default=None, max_length=120)
    start_timestamp: float = Field(..., ge=0.0)
    end_timestamp: Optional[float] = Field(default=None, ge=0.0)
    custom_text: Optional[str] = Field(default=None, max_length=4000)
    synthesize_audio: bool = True
    teaching_mode: str = Field(default="curriculum_guided", max_length=40)


class SimulationNarrationTimestampUpdate(BaseModel):
    start_timestamp: Optional[float] = Field(default=None, ge=0.0)
    end_timestamp: float = Field(..., ge=0.0)


class SimulationNarrationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    session_id: str
    video_id: Optional[str] = None
    order_index: int
    curriculum_stage: Optional[str] = None
    title: str
    script_text: str
    start_timestamp: float
    end_timestamp: Optional[float] = None
    audio_duration_seconds: Optional[float] = None
    audio_url: Optional[str] = None
    tts_engine: Optional[str] = None
    tts_error: Optional[str] = None
    teaching_mode: str
    source_references: list[dict[str, Any]] = Field(default_factory=list)
    evidence_classification: str
    created_at: datetime


class CurriculumStageDetail(BaseModel):
    stage_index: int
    id: str
    display_name: str
    what_it_covers: str
    why_it_matters: str
    relevant_anatomy: list[str]
    relevant_instruments: list[str]
    key_terminology: list[str]
    learning_questions: list[str]
    references: list[dict[str, Any]] = Field(default_factory=list)
    teaching_mode: str = "curriculum_guided"
    non_visual_notice: str


class SimulationEvidenceSummary(BaseModel):
    frame_captured: list[str]
    frame_inspected: list[str]
    ai_predictions: list[str]
    educator_verified: list[str]


class SimulationSessionSummary(BaseModel):
    session_id: str
    title: str
    procedure_type: str
    simulation_type: str
    duration_seconds: float
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    frames_captured_count: int
    frames_processed_count: int
    frames_dropped_count: int
    sampling_fps: float
    aruco_enabled: bool
    detected_marker_ids: list[int] = Field(default_factory=list)
    aruco_detection_events_count: int = 0
    ai_predictions_summary: str
    student_notes: list[dict[str, Any]] = Field(default_factory=list)
    educator_annotations: list[dict[str, Any]] = Field(default_factory=list)
    narration_segments_count: int = 0
    total_narrated_seconds: float = 0.0
    curriculum_stages_covered: list[str] = Field(default_factory=list)
    educational_learning_summary: str
    known_limitations: list[str] = Field(default_factory=list)
    unavailable_features: list[str] = Field(default_factory=list)
    competency_score_notice: str = (
        "No clinical competency, surgical skill grading, or patient safety score is calculated."
    )


class SimulationSessionDetailResponse(BaseModel):
    session: SimulationSessionRead
    recent_frames: list[SimulationFrameRead]
    events: list[SimulationEventRead]
    narration_segments: list[SimulationNarrationRead] = Field(default_factory=list)
    evidence_summary: SimulationEvidenceSummary
    summary: Optional[SimulationSessionSummary] = None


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
    kind: Literal["study_note", "bookmark"] = "study_note"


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
    narration_segments_linked: int = 0


class VideoSimulationSyncResponse(BaseModel):
    is_live_simulation_recording: bool
    session: Optional[SimulationSessionRead] = None
    narration_segments: list[SimulationNarrationRead] = Field(default_factory=list)
    summary: Optional[SimulationSessionSummary] = None
    captions_vtt_url: Optional[str] = None
    combined_export_url: Optional[str] = None
