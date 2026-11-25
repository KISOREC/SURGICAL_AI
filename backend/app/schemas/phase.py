"""Pydantic schemas for surgical phase recognition and verified phase annotations."""

from typing import Optional

from pydantic import BaseModel, Field


class PhaseDefinitionRead(BaseModel):
    id: str
    index: int
    display_name: str
    cholec80_name: str
    color: str
    educational_summary: str


class PhaseAdapterStatusRead(BaseModel):
    adapter_name: str
    model_version: str
    architecture: str
    ready: bool
    status: str
    reason: str
    procedure_scope: str
    supported_phases: list[str]


class PhaseModelsOverviewResponse(BaseModel):
    adapters: list[PhaseAdapterStatusRead]
    taxonomy: list[PhaseDefinitionRead]


class PhaseSegmentRead(BaseModel):
    phase_label: str
    display_name: str
    start_timestamp: float
    end_timestamp: float
    duration_seconds: float
    confidence: Optional[float] = None
    frame_count: Optional[int] = None
    uncertainty_flagged: bool = False
    verification_status: str


class PhaseAnalysisResponse(BaseModel):
    video_id: str
    model_status: str  # "completed" | "checkpoint_required" | "frames_required" | "invalid_checkpoint"
    model_name: str
    model_version: str
    device: str = "cpu"
    latency_ms: Optional[float] = None
    message: str
    segments: list[PhaseSegmentRead] = Field(default_factory=list)
    events_created_count: int = 0


class PhaseAnnotationSegmentInput(BaseModel):
    phase_label: str = Field(..., min_length=1, max_length=120)
    start_timestamp: float = Field(..., ge=0.0)
    end_timestamp: float = Field(..., ge=0.0)
    source: str = Field(default="educator_annotation", max_length=120)
    note: Optional[str] = Field(default=None, max_length=1000)


class PhaseAnnotationImportRequest(BaseModel):
    segments: list[PhaseAnnotationSegmentInput] = Field(..., min_length=1, max_length=200)
    replace_existing: bool = True
