"""Surgical phase recognition status, inference, and verified annotation import endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.database.session import get_db
from app.licensing.dependencies import require_feature
from app.schemas.phase import (
    PhaseAnalysisResponse,
    PhaseAnnotationImportRequest,
    PhaseModelsOverviewResponse,
)
from app.services import phase_service, video_service

router = APIRouter(tags=["phases"])


@router.get("/phases/models", response_model=PhaseModelsOverviewResponse)
async def list_phase_models(
    settings: Settings = Depends(get_settings),
) -> PhaseModelsOverviewResponse:
    """Inspect registered surgical phase models, checkpoint availability, and taxonomy."""
    return phase_service.get_phase_overview(settings)


@router.post(
    "/videos/{video_id}/analyze-phases",
    response_model=PhaseAnalysisResponse,
    dependencies=[Depends(require_feature("ffmpeg_processing"))],
)
async def analyze_video_phases(
    video_id: str,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> PhaseAnalysisResponse:
    """Run configured surgical phase recognition adapter over extracted video frames."""
    video = await video_service.get_video_or_404(db, video_id)
    return await phase_service.analyze_video_phases(db, settings, video)


@router.post(
    "/videos/{video_id}/phases/import",
    response_model=PhaseAnalysisResponse,
    dependencies=[Depends(require_feature("phase_annotation_import"))],
)
async def import_verified_phases(
    video_id: str,
    payload: PhaseAnnotationImportRequest,
    db: AsyncSession = Depends(get_db),
) -> PhaseAnalysisResponse:
    """Import human-reviewed or dataset ground-truth phase segments for educational study."""
    video = await video_service.get_video_or_404(db, video_id)
    return await phase_service.import_verified_phases(db, video, payload)
