"""Pydantic schemas for Medical Knowledge RAG, AI Surgical Instructor, Narration, and Q&A."""

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class KnowledgeReference(BaseModel):
    title: str
    source_title: str
    author: str
    publication_or_edition: str
    url_or_identifier: str
    page_or_section: str
    license: str
    educator_review_status: str = "verified_educational_content"


class KnowledgeChunkRead(KnowledgeReference):
    model_config = ConfigDict(from_attributes=True)

    id: str
    slug: str
    category: str
    procedure_type: str
    phase_id: Optional[str] = None
    content: str
    created_at: datetime


class KnowledgeChunkCreate(BaseModel):
    slug: str = Field(..., min_length=2, max_length=120)
    category: str = Field(..., min_length=2, max_length=80)
    procedure_type: str = Field(default="laparoscopic_cholecystectomy", max_length=120)
    phase_id: Optional[str] = Field(default=None, max_length=120)
    title: str = Field(..., min_length=2, max_length=255)
    source_title: str = Field(..., min_length=2, max_length=255)
    author: str = Field(..., min_length=2, max_length=255)
    publication_or_edition: str = Field(..., min_length=1, max_length=255)
    url_or_identifier: str = Field(..., min_length=1, max_length=512)
    page_or_section: str = Field(..., min_length=1, max_length=160)
    license: str = Field(..., min_length=2, max_length=120)
    content: str = Field(..., min_length=10, max_length=8000)


class KnowledgeSearchItem(BaseModel):
    chunk: KnowledgeChunkRead
    score: float


class KnowledgeSearchResponse(BaseModel):
    query: str
    items: list[KnowledgeSearchItem]
    total: int


class NarrationSegmentRead(BaseModel):
    id: str
    video_id: str
    order_index: int
    segment_type: str
    teaching_mode: str = "curriculum_guided"
    is_video_timestamped: bool = False
    phase_id: Optional[str] = None
    timestamp: float
    duration_seconds: Optional[float] = None
    title: str
    script_text: str
    recommended_pause: bool
    uncertainty_notice: Optional[str] = None
    audio_url: Optional[str] = None
    tts_engine: Optional[str] = None
    llm_provider: str
    verification_status: str
    references: list[dict[str, Any]] = Field(default_factory=list)
    created_at: datetime


class SelfCheckQuestion(BaseModel):
    id: str
    question: str
    options: list[str]
    correct_index: int
    explanation: str
    reference_slug: str


class LessonGenerateRequest(BaseModel):
    synthesize_audio: bool = True
    use_ollama: bool = True


class LessonOverviewResponse(BaseModel):
    video_id: str
    procedure_type: str
    teaching_mode: str = "curriculum_guided"
    llm_provider: str
    tts_engine: Optional[str] = None
    audio_generated_count: int = 0
    tts_error: Optional[str] = None
    segments: list[NarrationSegmentRead] = Field(default_factory=list)
    questions: list[SelfCheckQuestion] = Field(default_factory=list)
    references: list[dict[str, Any]] = Field(default_factory=list)
    educational_disclaimer: str


class StudentQuestionRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=1000)
    timestamp: float = Field(default=0.0, ge=0.0)
    use_ollama: bool = True


class StudentQuestionResponse(BaseModel):
    video_id: str
    timestamp: float
    question: str
    answer_summary: str
    frame_extracted: list[str]
    frame_inspected: list[str]
    ai_predictions: list[str]
    educator_verified: list[str]
    established_medical_knowledge: list[str]
    uncertain_or_unverified: list[str]
    references: list[dict[str, Any]] = Field(default_factory=list)
    llm_provider: str
    educational_disclaimer: str
