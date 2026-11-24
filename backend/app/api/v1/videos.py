"""Video ingestion, metadata, and HTTP byte-range streaming endpoints."""

from typing import Optional

from fastapi import APIRouter, Depends, File, Form, Header, Response, UploadFile, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.database.session import get_db
from app.schemas.video import VideoListResponse, VideoMetadataUpdate, VideoRead
from app.services import video_service

router = APIRouter(prefix="/videos", tags=["videos"])


@router.post("/upload", response_model=VideoRead, status_code=status.HTTP_201_CREATED)
async def upload_video(
    file: UploadFile = File(...),
    title: Optional[str] = Form(default=None),
    procedure_type: str = Form(default="laparoscopic_cholecystectomy"),
    description: Optional[str] = Form(default=None),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> VideoRead:
    """Upload an MP4 or MOV surgical/simulation video and store its metadata."""
    video = await video_service.save_uploaded_video(
        db=db,
        settings=settings,
        file=file,
        title=title,
        procedure_type=procedure_type,
        description=description,
    )
    return video_service.to_video_read(video)


@router.get("", response_model=VideoListResponse)
async def list_videos(db: AsyncSession = Depends(get_db)) -> VideoListResponse:
    """List all uploaded surgical learning videos."""
    videos = await video_service.list_videos(db)
    return VideoListResponse(
        items=[video_service.to_video_read(v) for v in videos],
        total=len(videos),
    )


@router.get("/{video_id}", response_model=VideoRead)
async def get_video(
    video_id: str, db: AsyncSession = Depends(get_db)
) -> VideoRead:
    """Retrieve metadata for a specific video."""
    video = await video_service.get_video_or_404(db, video_id)
    return video_service.to_video_read(video)


@router.patch("/{video_id}/metadata", response_model=VideoRead)
async def update_video_metadata(
    video_id: str,
    payload: VideoMetadataUpdate,
    db: AsyncSession = Depends(get_db),
) -> VideoRead:
    """Update lesson title/description or container dimensions/duration."""
    video = await video_service.get_video_or_404(db, video_id)
    updated = await video_service.update_video_metadata(db, video, payload)
    return video_service.to_video_read(updated)


@router.api_route("/{video_id}/stream", methods=["GET", "HEAD"])
async def stream_video(
    video_id: str,
    range_header: Optional[str] = Header(default=None, alias="Range"),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> Response:
    """Stream video content with HTTP 206 byte-range support for HTML5 seeking."""
    video = await video_service.get_video_or_404(db, video_id)
    file_path = video_service.resolve_video_file(settings, video)
    file_size = file_path.stat().st_size

    start, end, is_partial = video_service.parse_byte_range(range_header, file_size)
    content_length = end - start + 1

    headers = {
        "Accept-Ranges": "bytes",
        "Content-Length": str(content_length),
        "Content-Disposition": f'inline; filename="{video.original_filename}"',
    }
    if is_partial:
        headers["Content-Range"] = f"bytes {start}-{end}/{file_size}"

    status_code = (
        status.HTTP_206_PARTIAL_CONTENT if is_partial else status.HTTP_200_OK
    )

    return StreamingResponse(
        video_service.iter_file_range(file_path, start, end),
        status_code=status_code,
        media_type=video.content_type,
        headers=headers,
    )


@router.delete("/{video_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_video(
    video_id: str,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> Response:
    """Delete a video lesson and its stored media file."""
    video = await video_service.get_video_or_404(db, video_id)
    await video_service.delete_video(db, settings, video)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
