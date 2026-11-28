"""Business logic for video ingestion, metadata management, and HTTP range streaming."""

from collections.abc import AsyncIterator
from pathlib import Path
import re
import shutil
import uuid

import aiofiles
from fastapi import HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.models.video import Video
from app.schemas.video import VideoMetadataUpdate, VideoRead

UPLOAD_CHUNK_SIZE = 1024 * 1024  # 1 MiB
STREAM_CHUNK_SIZE = 256 * 1024  # 256 KiB

EXTENSION_CONTENT_TYPES = {
    ".mp4": "video/mp4",
    ".mov": "video/quicktime",
}

RANGE_HEADER_PATTERN = re.compile(r"^bytes=(\d*)-(\d*)$")


def to_video_read(video: Video) -> VideoRead:
    """Convert ORM Video instance to public VideoRead schema."""
    return VideoRead(
        id=video.id,
        title=video.title,
        procedure_type=video.procedure_type,
        description=video.description,
        source_type=video.source_type,
        original_filename=video.original_filename,
        content_type=video.content_type,
        file_size_bytes=video.file_size_bytes,
        duration_seconds=video.duration_seconds,
        fps=video.fps,
        width=video.width,
        height=video.height,
        codec=video.codec,
        frame_count=video.frame_count,
        thumbnail_url=f"/api/v1/videos/{video.id}/thumbnail" if video.thumbnail_path else None,
        status=video.status,
        created_at=video.created_at,
        updated_at=video.updated_at,
        stream_url=f"/api/v1/videos/{video.id}/stream",
    )


async def save_uploaded_video(
    db: AsyncSession,
    settings: Settings,
    file: UploadFile,
    title: str | None = None,
    procedure_type: str = "laparoscopic_cholecystectomy",
    description: str | None = None,
) -> Video:
    """Validate, stream to disk, and persist metadata for an uploaded MP4/MOV video."""
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file must include a filename.",
        )

    original_filename = Path(file.filename).name
    ext = Path(original_filename).suffix.lower()
    if ext not in settings.allowed_video_extensions:
        allowed = ", ".join(settings.allowed_video_extensions)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported video format '{ext or 'unknown'}'. Allowed formats: {allowed}.",
        )

    settings.ensure_storage_dirs()
    video_id = str(uuid.uuid4())
    stored_filename = f"{video_id}{ext}"
    dest_path = settings.videos_dir / stored_filename
    temp_path = settings.videos_dir / f".upload_{video_id}{ext}.tmp"

    total_bytes = 0
    try:
        async with aiofiles.open(temp_path, "wb") as out_file:
            while chunk := await file.read(UPLOAD_CHUNK_SIZE):
                total_bytes += len(chunk)
                if total_bytes > settings.max_upload_size_bytes:
                    raise HTTPException(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        detail=f"File exceeds maximum allowed size of {settings.max_upload_size_mb} MB.",
                    )
                await out_file.write(chunk)
    except Exception:
        temp_path.unlink(missing_ok=True)
        dest_path.unlink(missing_ok=True)
        raise
    finally:
        await file.close()

    if total_bytes == 0:
        temp_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded video file is empty.",
        )

    temp_path.replace(dest_path)

    clean_title = (title or Path(original_filename).stem).strip() or "Untitled Surgical Video"
    content_type = EXTENSION_CONTENT_TYPES.get(ext, file.content_type or "video/mp4")

    video = Video(
        id=video_id,
        title=clean_title,
        procedure_type=procedure_type.strip() or "laparoscopic_cholecystectomy",
        description=description.strip() if description else None,
        source_type="uploaded_video",
        original_filename=original_filename,
        stored_filename=stored_filename,
        storage_path=f"videos/{stored_filename}",
        content_type=content_type,
        file_size_bytes=total_bytes,
        status="uploaded",
    )

    db.add(video)
    await db.commit()
    await db.refresh(video)
    return video


async def list_videos(db: AsyncSession) -> list[Video]:
    """Return all surgical videos ordered newest first."""
    result = await db.execute(select(Video).order_by(Video.created_at.desc()))
    return list(result.scalars().all())


async def get_video_or_404(db: AsyncSession, video_id: str) -> Video:
    """Fetch a single video record or raise HTTP 404."""
    result = await db.execute(select(Video).where(Video.id == video_id))
    video = result.scalar_one_or_none()
    if video is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Video '{video_id}' was not found.",
        )
    return video


def resolve_video_file(settings: Settings, video: Video) -> Path:
    """Resolve the on-disk video file safely inside storage_path."""
    candidate = (settings.storage_path / video.storage_path).resolve()
    storage_root = settings.storage_path.resolve()
    if storage_root not in candidate.parents or not candidate.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Video media file is missing from local storage.",
        )
    return candidate


async def update_video_metadata(
    db: AsyncSession, video: Video, payload: VideoMetadataUpdate
) -> Video:
    """Update editable lesson details or probed video container metadata."""
    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(video, field, value)
    await db.commit()
    await db.refresh(video)
    return video


async def delete_video(db: AsyncSession, settings: Settings, video: Video) -> None:
    """Delete video metadata record and remove its stored media, thumbnail, and frames."""
    file_path = (settings.storage_path / video.storage_path).resolve()
    thumb_path = (settings.thumbnails_dir / f"{video.id}.jpg").resolve()
    frames_dir = (settings.frames_dir / video.id).resolve()
    narration_dir = (settings.narration_dir / video.id).resolve()
    storage_root = settings.storage_path.resolve()
    await db.delete(video)
    await db.commit()
    if storage_root in file_path.parents and file_path.is_file():
        file_path.unlink(missing_ok=True)
    if storage_root in thumb_path.parents and thumb_path.is_file():
        thumb_path.unlink(missing_ok=True)
    if storage_root in frames_dir.parents and frames_dir.is_dir():
        shutil.rmtree(frames_dir, ignore_errors=True)
    if storage_root in narration_dir.parents and narration_dir.is_dir():
        shutil.rmtree(narration_dir, ignore_errors=True)


def parse_byte_range(range_header: str | None, file_size: int) -> tuple[int, int, bool]:
    """Parse an HTTP Range header and return (start, end, is_partial)."""
    if not range_header:
        return 0, file_size - 1, False

    match = RANGE_HEADER_PATTERN.match(range_header.strip())
    if not match:
        raise HTTPException(
            status_code=status.HTTP_416_REQUESTED_RANGE_NOT_SATISFIABLE,
            detail="Malformed Range header.",
            headers={"Content-Range": f"bytes */{file_size}"},
        )

    start_str, end_str = match.groups()
    if not start_str and not end_str:
        raise HTTPException(
            status_code=status.HTTP_416_REQUESTED_RANGE_NOT_SATISFIABLE,
            detail="Empty byte range.",
            headers={"Content-Range": f"bytes */{file_size}"},
        )

    if not start_str:
        suffix_length = int(end_str)
        if suffix_length <= 0:
            raise HTTPException(
                status_code=status.HTTP_416_REQUESTED_RANGE_NOT_SATISFIABLE,
                detail="Invalid suffix byte range.",
                headers={"Content-Range": f"bytes */{file_size}"},
            )
        start = max(0, file_size - suffix_length)
        end = file_size - 1
    else:
        start = int(start_str)
        end = int(end_str) if end_str else file_size - 1

    if start >= file_size or end < start:
        raise HTTPException(
            status_code=status.HTTP_416_REQUESTED_RANGE_NOT_SATISFIABLE,
            detail="Requested byte range is out of bounds.",
            headers={"Content-Range": f"bytes */{file_size}"},
        )

    end = min(end, file_size - 1)
    return start, end, True


async def iter_file_range(
    file_path: Path, start: int, end: int
) -> AsyncIterator[bytes]:
    """Asynchronously stream [start, end] inclusive bytes from a video file."""
    remaining = end - start + 1
    async with aiofiles.open(file_path, "rb") as media_file:
        await media_file.seek(start)
        while remaining > 0:
            chunk = await media_file.read(min(STREAM_CHUNK_SIZE, remaining))
            if not chunk:
                break
            remaining -= len(chunk)
            yield chunk
