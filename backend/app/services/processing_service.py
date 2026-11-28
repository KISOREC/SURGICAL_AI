"""Orchestrates FFmpeg video analysis, frame indexing, and structured event storage."""

import asyncio
from pathlib import Path
import shutil

from fastapi import HTTPException, status
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.models.event import ExtractedFrame, SurgicalEvent
from app.models.video import Video
from app.schemas.event import (
    ExtractedFrameRead,
    PhasePayload,
    SurgicalEventCreate,
    SurgicalEventRead,
    VideoProcessResponse,
)
from app.services.video_service import resolve_video_file
from app.video_processing.ffmpeg_service import (
    FFmpegNotAvailableError,
    VideoProcessingError,
    extract_timestamped_frames,
    generate_thumbnail,
    probe_video,
)


def to_frame_read(frame: ExtractedFrame) -> ExtractedFrameRead:
    return ExtractedFrameRead(
        id=frame.id,
        video_id=frame.video_id,
        frame_index=frame.frame_index,
        timestamp_seconds=frame.timestamp_seconds,
        width=frame.width,
        height=frame.height,
        image_url=f"/api/v1/videos/{frame.video_id}/frames/{frame.id}/image",
        created_at=frame.created_at,
    )


def to_event_read(event: SurgicalEvent) -> SurgicalEventRead:
    phase = (
        PhasePayload(label=event.phase_label, confidence=event.phase_confidence)
        if event.phase_label
        else None
    )
    return SurgicalEventRead(
        id=event.id,
        video_id=event.video_id,
        session_id=event.session_id,
        timestamp=event.timestamp,
        duration_seconds=event.duration_seconds,
        event_type=event.event_type,
        procedure=event.procedure,
        phase=phase,
        observations=event.observations or [],
        anatomy=event.anatomy or [],
        instruments=event.instruments or [],
        annotations=event.annotations or [],
        educational_explanation=event.educational_explanation,
        references=event.references or [],
        evidence=event.evidence,
        model_name=event.model_name,
        model_version=event.model_version,
        verification_status=event.verification_status,
        created_at=event.created_at,
    )


async def process_video(
    db: AsyncSession,
    settings: Settings,
    video: Video,
    interval_seconds: float = 2.0,
    max_frames: int = 60,
) -> VideoProcessResponse:
    """Probe metadata, generate thumbnail, extract timestamped frames, and store baseline events."""
    video_file = resolve_video_file(settings, video)
    thumb_path = settings.thumbnails_dir / f"{video.id}.jpg"
    frames_dir = settings.frames_dir / video.id
    had_prior_thumbnail = thumb_path.is_file()

    def _run_ffmpeg_pipeline():
        probe = probe_video(video_file, settings)
        generate_thumbnail(
            video_file,
            thumb_path,
            settings,
            duration_seconds=probe.duration_seconds or video.duration_seconds,
        )
        extracted = extract_timestamped_frames(
            video_path=video_file,
            frames_dir=frames_dir,
            settings=settings,
            duration_seconds=probe.duration_seconds or video.duration_seconds,
            interval_seconds=interval_seconds,
            max_frames=max_frames,
        )
        return probe, extracted

    try:
        probe, extracted_frames = await asyncio.to_thread(_run_ffmpeg_pipeline)
    except FFmpegNotAvailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except VideoProcessingError as exc:
        if not had_prior_thumbnail:
            thumb_path.unlink(missing_ok=True)
        if video.status != "processed" and frames_dir.is_dir():
            shutil.rmtree(frames_dir, ignore_errors=True)
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    if probe.duration_seconds is not None:
        video.duration_seconds = probe.duration_seconds
    if probe.fps is not None:
        video.fps = probe.fps
    if probe.width is not None:
        video.width = probe.width
    if probe.height is not None:
        video.height = probe.height
    if probe.codec is not None:
        video.codec = probe.codec

    video.thumbnail_path = f"thumbnails/{video.id}.jpg"
    video.frame_count = len(extracted_frames)
    video.status = "processed"

    # Replace prior automated frames & system events while preserving user bookmarks/notes.
    await db.execute(delete(ExtractedFrame).where(ExtractedFrame.video_id == video.id))
    await db.execute(
        delete(SurgicalEvent).where(
            SurgicalEvent.video_id == video.id,
            SurgicalEvent.verification_status == "system_verified",
        )
    )

    frame_models: list[ExtractedFrame] = []
    for item in extracted_frames:
        rel_path = f"frames/{video.id}/{item.file_path.name}"
        frame_models.append(
            ExtractedFrame(
                video_id=video.id,
                frame_index=item.frame_index,
                timestamp_seconds=item.timestamp_seconds,
                storage_path=rel_path,
                width=item.width,
                height=item.height,
            )
        )
    db.add_all(frame_models)

    session_id = f"session_{video.id[:8]}"
    created_events: list[SurgicalEvent] = [
        SurgicalEvent(
            video_id=video.id,
            session_id=session_id,
            timestamp=0.0,
            duration_seconds=video.duration_seconds,
            event_type="video_ingestion",
            procedure=video.procedure_type,
            observations=[
                {
                    "kind": "media_probe",
                    "duration_seconds": video.duration_seconds,
                    "fps": video.fps,
                    "resolution": (
                        f"{video.width}x{video.height}"
                        if video.width and video.height
                        else None
                    ),
                    "codec": video.codec,
                    "frames_extracted": len(extracted_frames),
                }
            ],
            educational_explanation=(
                f"Video ingested and indexed ({len(extracted_frames)} timestamped frames extracted). "
                "Phase classification requires a validated model checkpoint in models/phase/ or "
                "educator-verified phase annotations."
            ),
            evidence={"source": "ffprobe_and_ffmpeg", "file": video.original_filename},
            model_name="ffmpeg_video_processor",
            model_version="v0.1",
            verification_status="system_verified",
        )
    ]

    for item in extracted_frames:
        created_events.append(
            SurgicalEvent(
                video_id=video.id,
                session_id=session_id,
                timestamp=item.timestamp_seconds,
                event_type="frame_sample",
                procedure=video.procedure_type,
                observations=[
                    {
                        "kind": "extracted_frame",
                        "frame_index": item.frame_index,
                        "timestamp_seconds": item.timestamp_seconds,
                    }
                ],
                evidence={
                    "frame_index": item.frame_index,
                    "filename": item.file_path.name,
                },
                model_name="ffmpeg_frame_sampler",
                model_version="v0.1",
                verification_status="system_verified",
            )
        )

    db.add_all(created_events)
    await db.commit()
    await db.refresh(video)

    return VideoProcessResponse(
        video_id=video.id,
        status=video.status,
        duration_seconds=video.duration_seconds,
        fps=video.fps,
        width=video.width,
        height=video.height,
        codec=video.codec,
        thumbnail_url=f"/api/v1/videos/{video.id}/thumbnail",
        extracted_frames_count=len(frame_models),
        events_created_count=len(created_events),
    )


async def list_frames(db: AsyncSession, video_id: str) -> list[ExtractedFrame]:
    result = await db.execute(
        select(ExtractedFrame)
        .where(ExtractedFrame.video_id == video_id)
        .order_by(ExtractedFrame.timestamp_seconds.asc(), ExtractedFrame.frame_index.asc())
    )
    return list(result.scalars().all())


async def get_frame_file_or_404(
    db: AsyncSession, settings: Settings, video_id: str, frame_id: str
) -> Path:
    result = await db.execute(
        select(ExtractedFrame).where(
            ExtractedFrame.id == frame_id, ExtractedFrame.video_id == video_id
        )
    )
    frame = result.scalar_one_or_none()
    if frame is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Extracted frame not found.",
        )
    candidate = (settings.storage_path / frame.storage_path).resolve()
    storage_root = settings.storage_path.resolve()
    if storage_root not in candidate.parents or not candidate.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Frame image missing from local storage.",
        )
    return candidate


async def list_events(db: AsyncSession, video_id: str) -> list[SurgicalEvent]:
    result = await db.execute(
        select(SurgicalEvent)
        .where(SurgicalEvent.video_id == video_id)
        .order_by(SurgicalEvent.timestamp.asc(), SurgicalEvent.created_at.asc())
    )
    return list(result.scalars().all())


async def create_user_event(
    db: AsyncSession, video: Video, payload: SurgicalEventCreate
) -> SurgicalEvent:
    event = SurgicalEvent(
        video_id=video.id,
        session_id=f"session_{video.id[:8]}",
        timestamp=round(payload.timestamp, 3),
        duration_seconds=payload.duration_seconds,
        event_type=payload.event_type,
        procedure=video.procedure_type,
        observations=[{"kind": "student_note", "title": payload.title}]
        if payload.title
        else [],
        educational_explanation=payload.note.strip(),
        evidence={"source": "manual_timeline_entry"},
        model_name="manual_annotation",
        model_version="v0.1",
        verification_status=payload.verification_status,
    )
    db.add(event)
    await db.commit()
    await db.refresh(event)
    return event


async def delete_event(db: AsyncSession, video_id: str, event_id: str) -> None:
    result = await db.execute(
        select(SurgicalEvent).where(
            SurgicalEvent.id == event_id, SurgicalEvent.video_id == video_id
        )
    )
    event = result.scalar_one_or_none()
    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Surgical event not found.",
        )
    await db.delete(event)
    await db.commit()
