"""AI Surgical Instructor lesson generation, offline TTS audio, and student Q&A endpoints."""

from typing import Optional

from fastapi import APIRouter, Body, Depends
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.database.session import get_db
from app.licensing.dependencies import require_feature
from app.schemas.instructor import (
    LessonGenerateRequest,
    LessonOverviewResponse,
    StudentQuestionRequest,
    StudentQuestionResponse,
)
from app.services import instructor_service, video_service

router = APIRouter(prefix="/videos/{video_id}", tags=["ai-instructor"])


@router.post(
    "/lesson/generate",
    response_model=LessonOverviewResponse,
    dependencies=[Depends(require_feature("lesson_generation"))],
)
async def generate_lesson(
    video_id: str,
    payload: Optional[LessonGenerateRequest] = Body(default=None),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> LessonOverviewResponse:
    """Generate structured surgical instructor narration, offline TTS WAV audio, and review questions."""
    video = await video_service.get_video_or_404(db, video_id)
    req = payload or LessonGenerateRequest()
    return await instructor_service.generate_structured_lesson(
        db=db,
        settings=settings,
        video=video,
        synthesize_audio=req.synthesize_audio,
        use_ollama=req.use_ollama,
    )


@router.get("/lesson", response_model=LessonOverviewResponse)
async def get_lesson(
    video_id: str,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> LessonOverviewResponse:
    """Retrieve stored AI Surgical Instructor narration segments, references, and self-check questions."""
    video = await video_service.get_video_or_404(db, video_id)
    return await instructor_service.get_lesson_overview(db, settings, video)


@router.get("/narration/{segment_id}/audio")
async def get_narration_audio(
    video_id: str,
    segment_id: str,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> FileResponse:
    """Stream generated offline TTS WAV audio for a lesson narration segment."""
    wav_path = await instructor_service.get_narration_audio_or_404(
        db, settings, video_id, segment_id
    )
    return FileResponse(wav_path, media_type="audio/wav")


@router.post(
    "/ask",
    response_model=StudentQuestionResponse,
    dependencies=[Depends(require_feature("ai_qa"))],
)
async def ask_instructor(
    video_id: str,
    payload: StudentQuestionRequest,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> StudentQuestionResponse:
    """Answer a student question anchored to a selected video timestamp with RAG citations."""
    video = await video_service.get_video_or_404(db, video_id)
    return await instructor_service.answer_student_question(
        db=db,
        settings=settings,
        video=video,
        question=payload.question,
        timestamp=payload.timestamp,
        use_ollama=payload.use_ollama,
    )
