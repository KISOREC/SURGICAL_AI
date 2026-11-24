"""Structured surgical event timeline endpoints."""

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db
from app.schemas.event import (
    SurgicalEventCreate,
    SurgicalEventListResponse,
    SurgicalEventRead,
)
from app.services import processing_service, video_service

router = APIRouter(prefix="/videos/{video_id}/events", tags=["events"])


@router.get("", response_model=SurgicalEventListResponse)
async def list_video_events(
    video_id: str, db: AsyncSession = Depends(get_db)
) -> SurgicalEventListResponse:
    """List timestamped structured surgical events for a video."""
    await video_service.get_video_or_404(db, video_id)
    events = await processing_service.list_events(db, video_id)
    return SurgicalEventListResponse(
        items=[processing_service.to_event_read(e) for e in events],
        total=len(events),
    )


@router.post("", response_model=SurgicalEventRead, status_code=status.HTTP_201_CREATED)
async def create_video_event(
    video_id: str,
    payload: SurgicalEventCreate,
    db: AsyncSession = Depends(get_db),
) -> SurgicalEventRead:
    """Create a timestamped study bookmark or educator note on the video timeline."""
    video = await video_service.get_video_or_404(db, video_id)
    event = await processing_service.create_user_event(db, video, payload)
    return processing_service.to_event_read(event)


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_video_event(
    video_id: str,
    event_id: str,
    db: AsyncSession = Depends(get_db),
) -> Response:
    """Delete a timeline event."""
    await video_service.get_video_or_404(db, video_id)
    await processing_service.delete_event(db, video_id, event_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
