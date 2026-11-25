"""Service orchestrating phase inference adapters and verified phase annotations."""

import asyncio
from pathlib import Path

from fastapi import HTTPException, status
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.models.event import ExtractedFrame, SurgicalEvent
from app.models.video import Video
from app.phase_recognition.base import FrameSampleInput
from app.phase_recognition.mstcn_adapter import MSTCNCheckpointAdapter
from app.phase_recognition.taxonomy import (
    CHOLEC80_PHASES,
    PHASE_BY_ID,
    normalize_phase_label,
)
from app.schemas.phase import (
    PhaseAdapterStatusRead,
    PhaseAnalysisResponse,
    PhaseAnnotationImportRequest,
    PhaseDefinitionRead,
    PhaseModelsOverviewResponse,
    PhaseSegmentRead,
)


def get_phase_overview(settings: Settings) -> PhaseModelsOverviewResponse:
    adapter = MSTCNCheckpointAdapter(settings)
    st = adapter.get_status()
    return PhaseModelsOverviewResponse(
        adapters=[
            PhaseAdapterStatusRead(
                adapter_name=st.adapter_name,
                model_version=st.model_version,
                architecture=st.architecture,
                ready=st.ready,
                status=st.status,
                reason=st.reason,
                procedure_scope=st.procedure_scope,
                supported_phases=st.supported_phases,
            )
        ],
        taxonomy=[
            PhaseDefinitionRead(
                id=p.id,
                index=p.index,
                display_name=p.display_name,
                cholec80_name=p.cholec80_name,
                color=p.color,
                educational_summary=p.educational_summary,
            )
            for p in CHOLEC80_PHASES
        ],
    )


async def analyze_video_phases(
    db: AsyncSession, settings: Settings, video: Video
) -> PhaseAnalysisResponse:
    """Run the configured phase adapter on extracted frames without fabricating predictions."""
    adapter = MSTCNCheckpointAdapter(settings)
    adapter_status = adapter.get_status()

    if not adapter_status.ready:
        return PhaseAnalysisResponse(
            video_id=video.id,
            model_status=adapter_status.status,
            model_name=adapter_status.adapter_name,
            model_version=adapter_status.model_version,
            device="cpu",
            latency_ms=None,
            message=adapter_status.reason,
            segments=[],
            events_created_count=0,
        )

    frames_result = await db.execute(
        select(ExtractedFrame)
        .where(ExtractedFrame.video_id == video.id)
        .order_by(ExtractedFrame.timestamp_seconds.asc(), ExtractedFrame.frame_index.asc())
    )
    frame_rows = list(frames_result.scalars().all())
    if not frame_rows:
        return PhaseAnalysisResponse(
            video_id=video.id,
            model_status="frames_required",
            model_name=adapter_status.adapter_name,
            model_version=adapter_status.model_version,
            device="cpu",
            latency_ms=None,
            message="Extract timestamped frames via FFmpeg before running phase recognition.",
            segments=[],
            events_created_count=0,
        )

    storage_root = settings.storage_path.resolve()
    inputs: list[FrameSampleInput] = []
    for row in frame_rows:
        candidate = (storage_root / row.storage_path).resolve()
        if storage_root in candidate.parents and candidate.is_file():
            inputs.append(
                FrameSampleInput(
                    frame_id=row.id,
                    frame_index=row.frame_index,
                    timestamp_seconds=row.timestamp_seconds,
                    image_path=candidate,
                )
            )

    if not inputs:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Extracted frame image files were not found on disk.",
        )

    inference = await asyncio.to_thread(
        adapter.predict,
        inputs,
        video.duration_seconds,
        settings.phase_confidence_threshold,
    )

    # Clear prior unverified AI phase predictions for this video; preserve user notes & verified annotations.
    await db.execute(
        delete(SurgicalEvent).where(
            SurgicalEvent.video_id == video.id,
            SurgicalEvent.event_type == "phase_prediction",
            SurgicalEvent.verification_status == "unverified",
        )
    )

    session_id = f"session_{video.id[:8]}"
    new_events: list[SurgicalEvent] = []
    segments_read: list[PhaseSegmentRead] = []

    for seg in inference.segments:
        phase_def = PHASE_BY_ID.get(seg.phase_label)
        uncertainty_note = (
            " Confidence is below threshold; treat prediction as uncertain."
            if seg.uncertainty_flagged
            else ""
        )
        summary = (
            phase_def.educational_summary
            if phase_def
            else f"Predicted surgical phase: {seg.display_name}."
        )
        new_events.append(
            SurgicalEvent(
                video_id=video.id,
                session_id=session_id,
                timestamp=seg.start_timestamp,
                duration_seconds=seg.duration_seconds,
                event_type="phase_prediction",
                procedure=video.procedure_type,
                phase_label=seg.phase_label,
                phase_confidence=seg.confidence,
                observations=[
                    {
                        "kind": "phase_segment",
                        "display_name": seg.display_name,
                        "start_timestamp": seg.start_timestamp,
                        "end_timestamp": seg.end_timestamp,
                        "frame_count": seg.frame_count,
                        "uncertainty_flagged": seg.uncertainty_flagged,
                    }
                ],
                educational_explanation=(
                    f"AI phase prediction (unverified): {seg.display_name} "
                    f"(confidence {seg.confidence:.0%}). {summary}{uncertainty_note}"
                ),
                evidence={
                    **seg.evidence,
                    "device": inference.device,
                    "latency_ms": inference.latency_ms,
                },
                model_name=inference.model_name,
                model_version=inference.model_version,
                verification_status="unverified",
            )
        )
        segments_read.append(
            PhaseSegmentRead(
                phase_label=seg.phase_label,
                display_name=seg.display_name,
                start_timestamp=seg.start_timestamp,
                end_timestamp=seg.end_timestamp,
                duration_seconds=seg.duration_seconds,
                confidence=seg.confidence,
                frame_count=seg.frame_count,
                uncertainty_flagged=seg.uncertainty_flagged,
                verification_status="unverified",
            )
        )

    db.add_all(new_events)
    await db.commit()

    return PhaseAnalysisResponse(
        video_id=video.id,
        model_status="completed",
        model_name=inference.model_name,
        model_version=inference.model_version,
        device=inference.device,
        latency_ms=inference.latency_ms,
        message=(
            f"Analyzed {len(inputs)} frames across {len(segments_read)} phase segment(s) "
            f"in {inference.latency_ms} ms on CPU."
        ),
        segments=segments_read,
        events_created_count=len(new_events),
    )


async def import_verified_phases(
    db: AsyncSession, video: Video, payload: PhaseAnnotationImportRequest
) -> PhaseAnalysisResponse:
    """Import human/dataset-verified phase segments for educational playback and evaluation."""
    if payload.replace_existing:
        await db.execute(
            delete(SurgicalEvent).where(
                SurgicalEvent.video_id == video.id,
                SurgicalEvent.event_type == "phase_prediction",
                SurgicalEvent.verification_status == "verified_annotation",
            )
        )

    session_id = f"session_{video.id[:8]}"
    created_events: list[SurgicalEvent] = []
    segments_read: list[PhaseSegmentRead] = []

    for item in payload.segments:
        if item.end_timestamp < item.start_timestamp:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="end_timestamp must be greater than or equal to start_timestamp.",
            )
        normalized = normalize_phase_label(item.phase_label)
        canonical_label = normalized.id if normalized else item.phase_label.strip()
        display_name = normalized.display_name if normalized else item.phase_label.strip()
        duration = round(item.end_timestamp - item.start_timestamp, 3)

        explanation = item.note or (
            normalized.educational_summary
            if normalized
            else f"Verified surgical phase: {display_name}."
        )
        created_events.append(
            SurgicalEvent(
                video_id=video.id,
                session_id=session_id,
                timestamp=round(item.start_timestamp, 3),
                duration_seconds=duration,
                event_type="phase_prediction",
                procedure=video.procedure_type,
                phase_label=canonical_label,
                phase_confidence=1.0,
                observations=[
                    {
                        "kind": "verified_phase_segment",
                        "display_name": display_name,
                        "start_timestamp": round(item.start_timestamp, 3),
                        "end_timestamp": round(item.end_timestamp, 3),
                    }
                ],
                educational_explanation=explanation,
                evidence={"source": item.source},
                model_name=item.source,
                model_version="verified",
                verification_status="verified_annotation",
            )
        )
        segments_read.append(
            PhaseSegmentRead(
                phase_label=canonical_label,
                display_name=display_name,
                start_timestamp=round(item.start_timestamp, 3),
                end_timestamp=round(item.end_timestamp, 3),
                duration_seconds=duration,
                confidence=1.0,
                frame_count=None,
                uncertainty_flagged=False,
                verification_status="verified_annotation",
            )
        )

    db.add_all(created_events)
    await db.commit()

    return PhaseAnalysisResponse(
        video_id=video.id,
        model_status="completed",
        model_name="verified_annotation_import",
        model_version="verified",
        device="human_reviewed",
        latency_ms=0.0,
        message=f"Imported {len(created_events)} verified phase annotation segment(s).",
        segments=segments_read,
        events_created_count=len(created_events),
    )
