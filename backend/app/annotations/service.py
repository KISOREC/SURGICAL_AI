"""Business logic for visual annotations and non-spatial educational callout sync."""

from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.annotation import VideoAnnotation
from app.models.event import SurgicalEvent
from app.models.video import Video
from app.phase_recognition.taxonomy import PHASE_BY_ID
from app.schemas.annotation import (
    AnnotationCreate,
    AnnotationImportRequest,
    AnnotationRead,
    AnnotationTarget,
    NormalizedPoint,
)


def to_annotation_read(row: VideoAnnotation) -> AnnotationRead:
    target: AnnotationTarget | None = None
    if row.target_x is not None and row.target_y is not None:
        pts = (
            [NormalizedPoint(x=p["x"], y=p["y"]) for p in row.outline_points]
            if row.outline_points
            else None
        )
        target = AnnotationTarget(
            x=row.target_x,
            y=row.target_y,
            width=row.target_w,
            height=row.target_h,
            points=pts,
        )
    return AnnotationRead(
        id=row.id,
        video_id=row.video_id,
        timestamp=row.timestamp,
        duration=row.duration,
        type=row.annotation_type,  # type: ignore[arg-type]
        category=row.category,  # type: ignore[arg-type]
        target=target,
        label=row.label,
        explanation=row.explanation,
        source=row.source,  # type: ignore[arg-type]
        model_name=row.model_name,
        confidence=row.confidence,
        dim_background=row.dim_background,
        zoom_factor=row.zoom_factor,
        freeze_frame=row.freeze_frame,
        created_at=row.created_at,
    )


def _build_model(video_id: str, payload: AnnotationCreate) -> VideoAnnotation:
    pts = (
        [{"x": p.x, "y": p.y} for p in payload.target.points]
        if payload.target and payload.target.points
        else None
    )
    return VideoAnnotation(
        video_id=video_id,
        timestamp=round(payload.timestamp, 3),
        duration=round(payload.duration, 3),
        annotation_type=payload.type,
        category=payload.category,
        target_x=round(payload.target.x, 4) if payload.target else None,
        target_y=round(payload.target.y, 4) if payload.target else None,
        target_w=(
            round(payload.target.width, 4)
            if payload.target and payload.target.width is not None
            else None
        ),
        target_h=(
            round(payload.target.height, 4)
            if payload.target and payload.target.height is not None
            else None
        ),
        outline_points=pts,
        label=payload.label.strip(),
        explanation=payload.explanation.strip() if payload.explanation else None,
        source=payload.source,
        model_name=payload.model_name,
        confidence=round(payload.confidence, 4),
        dim_background=payload.dim_background,
        zoom_factor=payload.zoom_factor,
        freeze_frame=payload.freeze_frame,
    )


async def list_annotations(db: AsyncSession, video_id: str) -> list[VideoAnnotation]:
    res = await db.execute(
        select(VideoAnnotation)
        .where(VideoAnnotation.video_id == video_id)
        .order_by(VideoAnnotation.timestamp.asc(), VideoAnnotation.created_at.asc())
    )
    return list(res.scalars().all())


async def create_annotation(
    db: AsyncSession, video: Video, payload: AnnotationCreate
) -> VideoAnnotation:
    row = _build_model(video.id, payload)
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return row


async def import_annotations(
    db: AsyncSession, video: Video, payload: AnnotationImportRequest
) -> list[VideoAnnotation]:
    if payload.replace_source:
        await db.execute(
            delete(VideoAnnotation).where(
                VideoAnnotation.video_id == video.id,
                VideoAnnotation.source == payload.replace_source,
            )
        )
    rows = [_build_model(video.id, item) for item in payload.annotations]
    db.add_all(rows)
    await db.commit()
    for row in rows:
        await db.refresh(row)
    return rows


async def sync_phase_callouts(
    db: AsyncSession, video: Video
) -> list[VideoAnnotation]:
    """Generate non-spatial educational callout overlays from phase events without inventing coordinates."""
    events_res = await db.execute(
        select(SurgicalEvent)
        .where(
            SurgicalEvent.video_id == video.id,
            SurgicalEvent.event_type == "phase_prediction",
        )
        .order_by(SurgicalEvent.timestamp.asc())
    )
    phase_events = list(events_res.scalars().all())

    await db.execute(
        delete(VideoAnnotation).where(
            VideoAnnotation.video_id == video.id,
            VideoAnnotation.source == "educator_callout",
        )
    )

    created: list[VideoAnnotation] = []
    if not phase_events:
        created.append(
            VideoAnnotation(
                video_id=video.id,
                timestamp=0.0,
                duration=min(6.0, video.duration_seconds or 6.0),
                annotation_type="callout",
                category="safety_callout",
                label="Visual localization unavailable — educational text panel",
                explanation=(
                    "No CV detections, segmentations, or educator-placed spatial markers are "
                    "loaded yet, and curriculum stages are not mapped to detected video timestamps. "
                    "Place verified markers directly on the video frame or import CV bounding boxes."
                ),
                source="educator_callout",
                model_name="uncertainty_fallback",
                confidence=1.0,
                dim_background=False,
                zoom_factor=2.0,
                freeze_frame=False,
            )
        )
    else:
        for ev in phase_events:
            phase_def = PHASE_BY_ID.get(ev.phase_label or "")
            display = phase_def.display_name if phase_def else (ev.phase_label or "Phase")
            summary = (
                phase_def.educational_summary
                if phase_def
                else (ev.educational_explanation or display)
            )
            dur = max(3.0, min(8.0, ev.duration_seconds or 5.0))
            conf = ev.phase_confidence if ev.phase_confidence is not None else 1.0
            created.append(
                VideoAnnotation(
                    video_id=video.id,
                    timestamp=ev.timestamp,
                    duration=round(dur, 2),
                    annotation_type="callout",
                    category="safety_callout",
                    label=f"Stage Context: {display} ({ev.verification_status})",
                    explanation=(
                        f"{summary} (Spatial arrow omitted because exact anatomical coordinates "
                        "require CV localization or verified manual placement.)"
                    ),
                    source="educator_callout",
                    model_name=ev.model_name,
                    confidence=round(conf, 4),
                    dim_background=False,
                    zoom_factor=2.0,
                    freeze_frame=(
                        ev.phase_label in ("calot_triangle_dissection", "clipping_cutting")
                    ),
                )
            )

    db.add_all(created)
    await db.commit()
    for row in created:
        await db.refresh(row)
    return created


async def delete_annotation(
    db: AsyncSession, video_id: str, annotation_id: str
) -> None:
    res = await db.execute(
        select(VideoAnnotation).where(
            VideoAnnotation.id == annotation_id, VideoAnnotation.video_id == video_id
        )
    )
    row = res.scalar_one_or_none()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Annotation not found.",
        )
    await db.delete(row)
    await db.commit()
