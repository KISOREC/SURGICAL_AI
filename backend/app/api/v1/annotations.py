"""Visual annotation overlay CRUD and uncertainty-aware callout sync endpoints."""

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.annotations import service as annotation_service
from app.database.session import get_db
from app.licensing.dependencies import require_feature
from app.schemas.annotation import (
    AnnotationCreate,
    AnnotationImportRequest,
    AnnotationListResponse,
    AnnotationRead,
)
from app.services import video_service

router = APIRouter(prefix="/videos/{video_id}/annotations", tags=["annotations"])


@router.get("", response_model=AnnotationListResponse)
async def list_video_annotations(
    video_id: str, db: AsyncSession = Depends(get_db)
) -> AnnotationListResponse:
    """List timestamped visual overlays and callouts for a video."""
    await video_service.get_video_or_404(db, video_id)
    rows = await annotation_service.list_annotations(db, video_id)
    return AnnotationListResponse(
        items=[annotation_service.to_annotation_read(r) for r in rows],
        total=len(rows),
    )


@router.post(
    "",
    response_model=AnnotationRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_feature("visual_annotations"))],
)
async def create_video_annotation(
    video_id: str,
    payload: AnnotationCreate,
    db: AsyncSession = Depends(get_db),
) -> AnnotationRead:
    """Create a verified annotation or CV detection overlay at normalized [0..1] coordinates."""
    video = await video_service.get_video_or_404(db, video_id)
    row = await annotation_service.create_annotation(db, video, payload)
    return annotation_service.to_annotation_read(row)


@router.post(
    "/import",
    response_model=AnnotationListResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_feature("visual_annotations"))],
)
async def import_video_annotations(
    video_id: str,
    payload: AnnotationImportRequest,
    db: AsyncSession = Depends(get_db),
) -> AnnotationListResponse:
    """Batch import verified annotations or CV/segmentation detections."""
    video = await video_service.get_video_or_404(db, video_id)
    rows = await annotation_service.import_annotations(db, video, payload)
    return AnnotationListResponse(
        items=[annotation_service.to_annotation_read(r) for r in rows],
        total=len(rows),
    )


@router.post(
    "/sync-callouts",
    response_model=AnnotationListResponse,
    dependencies=[Depends(require_feature("visual_annotations"))],
)
async def sync_educational_callouts(
    video_id: str, db: AsyncSession = Depends(get_db)
) -> AnnotationListResponse:
    """Generate non-spatial educational text callouts synchronized to surgical phases."""
    video = await video_service.get_video_or_404(db, video_id)
    rows = await annotation_service.sync_phase_callouts(db, video)
    return AnnotationListResponse(
        items=[annotation_service.to_annotation_read(r) for r in rows],
        total=len(rows),
    )


@router.delete("/{annotation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_video_annotation(
    video_id: str,
    annotation_id: str,
    db: AsyncSession = Depends(get_db),
) -> Response:
    """Delete a visual annotation."""
    await video_service.get_video_or_404(db, video_id)
    await annotation_service.delete_annotation(db, video_id, annotation_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
