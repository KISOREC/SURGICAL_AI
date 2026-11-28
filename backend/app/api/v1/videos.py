"""Video ingestion, metadata, and HTTP byte-range streaming endpoints."""

from typing import Optional

from fastapi import APIRouter, Body, Depends, File, Form, Header, HTTPException, Response, UploadFile, status
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.database.session import get_db
from app.licensing.dependencies import require_feature
from app.schemas.event import ExtractedFrameListResponse, VideoProcessRequest, VideoProcessResponse
from app.schemas.simulation import VideoSimulationSyncResponse
from app.schemas.video import VideoListResponse, VideoMetadataUpdate, VideoRead
from app.services import processing_service, simulation_service, video_service

router = APIRouter(prefix="/videos", tags=["videos"])


@router.post(
    "/upload",
    response_model=VideoRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_feature("video_upload"))],
)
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
    # Auto-process metadata, thumbnail, and timestamped frames when FFmpeg can decode the media.
    try:
        from app.video_processing.ffmpeg_service import probe_video, resolve_ffprobe_bin

        auto_interval = 2.5
        if resolve_ffprobe_bin(settings):
            probe = probe_video(video_service.resolve_video_file(settings, video), settings)
            if probe.duration_seconds and probe.duration_seconds < 15.0:
                auto_interval = max(0.5, round(probe.duration_seconds / 5.0, 2))
        await processing_service.process_video(
            db=db,
            settings=settings,
            video=video,
            interval_seconds=auto_interval,
            max_frames=60,
        )
        await db.refresh(video)
    except Exception:
        pass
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


@router.post(
    "/{video_id}/process",
    response_model=VideoProcessResponse,
    dependencies=[Depends(require_feature("ffmpeg_processing"))],
)
async def process_video(
    video_id: str,
    payload: Optional[VideoProcessRequest] = Body(default=None),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> VideoProcessResponse:
    """Run FFmpeg metadata probing, thumbnail generation, and timestamped frame extraction."""
    video = await video_service.get_video_or_404(db, video_id)
    req = payload or VideoProcessRequest()
    return await processing_service.process_video(
        db=db,
        settings=settings,
        video=video,
        interval_seconds=req.interval_seconds,
        max_frames=req.max_frames,
    )


@router.get("/{video_id}/thumbnail")
async def get_video_thumbnail(
    video_id: str,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> FileResponse:
    """Serve the generated JPEG thumbnail for a video lesson."""
    video = await video_service.get_video_or_404(db, video_id)
    if not video.thumbnail_path:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Thumbnail has not been generated for this video yet.",
        )
    candidate = (settings.storage_path / video.thumbnail_path).resolve()
    if settings.storage_path.resolve() not in candidate.parents or not candidate.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Thumbnail file is missing from local storage.",
        )
    return FileResponse(
        candidate,
        media_type="image/jpeg",
        headers={"Cache-Control": "no-cache"},
    )


@router.get("/{video_id}/frames", response_model=ExtractedFrameListResponse)
async def list_video_frames(
    video_id: str, db: AsyncSession = Depends(get_db)
) -> ExtractedFrameListResponse:
    """List extracted timestamped frames for a video."""
    await video_service.get_video_or_404(db, video_id)
    frames = await processing_service.list_frames(db, video_id)
    return ExtractedFrameListResponse(
        items=[processing_service.to_frame_read(f) for f in frames],
        total=len(frames),
    )


@router.get("/{video_id}/frames/{frame_id}/image")
async def get_frame_image(
    video_id: str,
    frame_id: str,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> FileResponse:
    """Serve an extracted JPEG frame image."""
    frame_file = await processing_service.get_frame_file_or_404(
        db, settings, video_id, frame_id
    )
    return FileResponse(frame_file, media_type="image/jpeg")


@router.get("/{video_id}/simulation-sync", response_model=VideoSimulationSyncResponse)
async def get_video_simulation_sync(
    video_id: str,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> VideoSimulationSyncResponse:
    """Return preserved live-simulation synchronized narration & session summary for recorded simulations."""
    video = await video_service.get_video_or_404(db, video_id)
    return await simulation_service.get_video_simulation_sync(db, settings, video)
