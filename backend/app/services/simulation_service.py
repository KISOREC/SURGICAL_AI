"""Live simulation session management, bounded frame processing, Q&A, and recording handoff."""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from pathlib import Path
import shutil
import subprocess
import time
import uuid

import aiofiles
import cv2
import numpy as np
from fastapi import HTTPException, UploadFile, status
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.medical_knowledge.retriever import retrieve_knowledge
from app.models.event import SurgicalEvent
from app.models.simulation import SimulationEvent, SimulationFrame, SimulationSession
from app.models.video import Video
from app.schemas.instructor import KnowledgeReference
from app.schemas.simulation import (
    SimulationEventRead,
    SimulationEvidenceSummary,
    SimulationFrameIngestResponse,
    SimulationFrameRead,
    SimulationNoteCreate,
    SimulationQuestionResponse,
    SimulationRecordingUploadResponse,
    SimulationSessionCreate,
    SimulationSessionDetailResponse,
    SimulationSessionRead,
    SimulationStatusOverview,
)
from app.services import processing_service
from app.services.instructor_service import (
    EDUCATIONAL_DISCLAIMER,
    INSTRUCTOR_SYSTEM_PROMPT,
    MIN_QA_RELEVANCE_SCORE,
    _dedupe_references,
    _query_overlaps_chunk,
)
from app.services.llm_adapter import (
    GroundedTemplateAdapter,
    OllamaLLMAdapter,
    format_knowledge_context,
)
from app.surgical_vision.aruco_tracker import OpenCVArucoTracker
from app.surgical_vision.instrument_adapter import CheckpointInstrumentAdapter
from app.video_processing.ffmpeg_service import resolve_ffmpeg_bin

MAX_RETAINED_FRAMES_PER_SESSION = 120
MAX_SIM_FRAME_BYTES = 5 * 1024 * 1024  # 5 MiB per sampled JPEG frame
MAX_RECORDING_BYTES = 512 * 1024 * 1024  # 512 MiB cap for local browser recordings

_SESSION_LOCKS: dict[str, asyncio.Lock] = {}


def _get_session_lock(session_id: str) -> asyncio.Lock:
    lock = _SESSION_LOCKS.get(session_id)
    if lock is None:
        lock = asyncio.Lock()
        _SESSION_LOCKS[session_id] = lock
    return lock


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _as_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def _compute_live_elapsed(session: SimulationSession) -> float:
    base = float(session.elapsed_seconds or 0.0)
    if session.status == "active" and session.active_segment_started_at is not None:
        started = _as_utc(session.active_segment_started_at)
        assert started is not None
        delta = (_utc_now() - started).total_seconds()
        return round(max(0.0, base + delta), 2)
    return round(max(0.0, base), 2)


def to_session_read(session: SimulationSession) -> SimulationSessionRead:
    return SimulationSessionRead(
        id=session.id,
        title=session.title,
        procedure_type=session.procedure_type,
        camera_label=session.camera_label,
        status=session.status,  # type: ignore[arg-type]
        sampling_fps=session.sampling_fps,
        aruco_enabled=session.aruco_enabled,
        drop_policy=session.drop_policy,
        started_at=session.started_at,
        paused_at=session.paused_at,
        ended_at=session.ended_at,
        elapsed_seconds=_compute_live_elapsed(session),
        frames_captured_count=session.frames_captured_count,
        frames_processed_count=session.frames_processed_count,
        frames_dropped_count=session.frames_dropped_count,
        last_processing_ms=session.last_processing_ms,
        recorded_video_id=session.recorded_video_id,
        notes=session.notes,
        created_at=session.created_at,
        updated_at=session.updated_at,
    )


def to_sim_frame_read(frame: SimulationFrame) -> SimulationFrameRead:
    return SimulationFrameRead(
        id=frame.id,
        session_id=frame.session_id,
        frame_index=frame.frame_index,
        timestamp_seconds=frame.timestamp_seconds,
        width=frame.width,
        height=frame.height,
        processing_ms=frame.processing_ms,
        aruco_markers=frame.aruco_markers or [],
        instrument_status=frame.instrument_status,
        image_url=f"/api/v1/simulation/sessions/{frame.session_id}/frames/{frame.id}/image",
        created_at=frame.created_at,
    )


def to_sim_event_read(ev: SimulationEvent) -> SimulationEventRead:
    return SimulationEventRead(
        id=ev.id,
        session_id=ev.session_id,
        timestamp=ev.timestamp,
        event_type=ev.event_type,
        procedure=ev.procedure,
        observations=ev.observations or [],
        instruments=ev.instruments or [],
        educational_explanation=ev.educational_explanation,
        evidence=ev.evidence,
        model_name=ev.model_name,
        model_version=ev.model_version,
        verification_status=ev.verification_status,
        created_at=ev.created_at,
    )


def get_simulation_status_overview(settings: Settings) -> SimulationStatusOverview:
    inst = CheckpointInstrumentAdapter(settings).get_status()
    aruco = OpenCVArucoTracker()
    return SimulationStatusOverview(
        instrument_adapter={
            "adapter_name": inst.adapter_name,
            "model_version": inst.model_version,
            "architecture": inst.architecture,
            "ready": inst.ready,
            "status": inst.status,
            "reason": inst.reason,
            "supported_instruments": inst.supported_instruments,
        },
        aruco_available=aruco.is_available(),
        aruco_dictionary=aruco.dictionary_name,
        frame_drop_policy=(
            "Non-blocking single-slot backpressure: frames arriving while the sampler is busy "
            "are dropped and counted so the browser camera preview never stalls. Retention capped "
            f"at {MAX_RETAINED_FRAMES_PER_SESSION} frames per session."
        ),
        default_sampling_fps=1.5,
        max_sampling_fps=5.0,
        educational_disclaimer=EDUCATIONAL_DISCLAIMER,
    )


def build_evidence_summary(
    settings: Settings,
    session: SimulationSession,
    recent_frames: list[SimulationFrame],
    events: list[SimulationEvent],
) -> SimulationEvidenceSummary:
    inst_status = CheckpointInstrumentAdapter(settings).get_status()
    latest_frame = recent_frames[-1] if recent_frames else None

    if latest_frame:
        frame_captured = [
            f"Latest frame #{latest_frame.frame_index} captured at {latest_frame.timestamp_seconds:.2f}s "
            f"({session.frames_processed_count} processed, {session.frames_dropped_count} dropped). "
            "Frame captured; automated surgical instrument/phase interpretation is unavailable unless a model is loaded."
        ]
    else:
        frame_captured = [
            f"No sampled frames captured yet in session '{session.title}'."
        ]

    frame_inspected: list[str] = []
    if latest_frame and session.aruco_enabled:
        if latest_frame.aruco_markers:
            ids = [str(m.get("marker_id")) for m in latest_frame.aruco_markers]
            frame_inspected.append(
                f"OpenCV ArUco detector ({OpenCVArucoTracker().dictionary_name}) inspected frame "
                f"#{latest_frame.frame_index} at {latest_frame.timestamp_seconds:.2f}s and found 2D marker ID(s): {', '.join(ids)} (uncalibrated 2D only)."
            )
        else:
            frame_inspected.append(
                f"OpenCV ArUco detector inspected frame #{latest_frame.frame_index} at "
                f"{latest_frame.timestamp_seconds:.2f}s: 0 markers detected."
            )
    if not inst_status.ready:
        frame_inspected.append(
            "Surgical instrument & anatomy detector did NOT inspect frames (checkpoint_required)."
        )

    ai_predictions = [
        f"Instrument detector status: {inst_status.status} — {inst_status.reason}"
        if not inst_status.ready
        else f"Instrument detector ready: {inst_status.adapter_name} ({inst_status.model_version})."
    ]

    user_notes = [e for e in events if e.verification_status in ("user_note", "verified_annotation")]
    if user_notes:
        educator_verified = [
            f"Session note at {e.timestamp:.2f}s ({e.verification_status}): {e.educational_explanation}"
            for e in user_notes[-5:]
        ]
    else:
        educator_verified = [
            "No educator-verified annotations or study notes recorded in this session yet."
        ]

    return SimulationEvidenceSummary(
        frame_captured=frame_captured,
        frame_inspected=frame_inspected,
        ai_predictions=ai_predictions,
        educator_verified=educator_verified,
    )


async def create_session(
    db: AsyncSession, payload: SimulationSessionCreate
) -> SimulationSession:
    session = SimulationSession(
        title=payload.title.strip() or "Laparoscopic Simulation Practice",
        procedure_type=payload.procedure_type.strip() or "laparoscopic_cholecystectomy",
        camera_label=payload.camera_label.strip() if payload.camera_label else None,
        status="created",
        sampling_fps=payload.sampling_fps,
        aruco_enabled=payload.aruco_enabled,
        notes=payload.notes.strip() if payload.notes else None,
    )
    db.add(session)
    await db.commit()
    await db.refresh(session)
    return session


async def list_sessions(db: AsyncSession) -> list[SimulationSession]:
    res = await db.execute(
        select(SimulationSession).order_by(SimulationSession.created_at.desc())
    )
    return list(res.scalars().all())


async def get_session_or_404(
    db: AsyncSession, session_id: str
) -> SimulationSession:
    res = await db.execute(
        select(SimulationSession).where(SimulationSession.id == session_id)
    )
    session = res.scalar_one_or_none()
    if session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Simulation session '{session_id}' was not found.",
        )
    return session


async def start_session(
    db: AsyncSession, session: SimulationSession
) -> SimulationSession:
    if session.status == "completed":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Completed simulation sessions cannot be restarted; create a new session.",
        )
    now = _utc_now()
    if session.started_at is None:
        session.started_at = now
    if session.status != "active":
        session.active_segment_started_at = now
        session.paused_at = None
        session.status = "active"
        db.add(
            SimulationEvent(
                session_id=session.id,
                timestamp=_compute_live_elapsed(session),
                event_type="session_started",
                procedure=session.procedure_type,
                observations=[{"kind": "session_lifecycle", "state": "active"}],
                educational_explanation="Live simulation session started (educational practice only).",
                model_name="simulation_session_manager",
                model_version="v0.1",
                verification_status="system_verified",
            )
        )
    await db.commit()
    await db.refresh(session)
    return session


async def pause_session(
    db: AsyncSession, session: SimulationSession
) -> SimulationSession:
    if session.status != "active":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot pause session in status '{session.status}'.",
        )
    session.elapsed_seconds = _compute_live_elapsed(session)
    session.active_segment_started_at = None
    session.paused_at = _utc_now()
    session.status = "paused"
    db.add(
        SimulationEvent(
            session_id=session.id,
            timestamp=session.elapsed_seconds,
            event_type="session_paused",
            procedure=session.procedure_type,
            observations=[{"kind": "session_lifecycle", "state": "paused"}],
            educational_explanation="Live simulation session paused.",
            model_name="simulation_session_manager",
            model_version="v0.1",
            verification_status="system_verified",
        )
    )
    await db.commit()
    await db.refresh(session)
    return session


async def resume_session(
    db: AsyncSession, session: SimulationSession
) -> SimulationSession:
    if session.status != "paused":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot resume session in status '{session.status}'.",
        )
    session.active_segment_started_at = _utc_now()
    session.paused_at = None
    session.status = "active"
    db.add(
        SimulationEvent(
            session_id=session.id,
            timestamp=_compute_live_elapsed(session),
            event_type="session_resumed",
            procedure=session.procedure_type,
            observations=[{"kind": "session_lifecycle", "state": "active"}],
            educational_explanation="Live simulation session resumed.",
            model_name="simulation_session_manager",
            model_version="v0.1",
            verification_status="system_verified",
        )
    )
    await db.commit()
    await db.refresh(session)
    return session


async def stop_session(
    db: AsyncSession, session: SimulationSession
) -> SimulationSession:
    if session.status == "completed":
        return session
    session.elapsed_seconds = _compute_live_elapsed(session)
    session.active_segment_started_at = None
    session.ended_at = _utc_now()
    session.status = "completed"
    db.add(
        SimulationEvent(
            session_id=session.id,
            timestamp=session.elapsed_seconds,
            event_type="session_completed",
            procedure=session.procedure_type,
            observations=[
                {
                    "kind": "session_lifecycle",
                    "state": "completed",
                    "frames_processed": session.frames_processed_count,
                    "frames_dropped": session.frames_dropped_count,
                }
            ],
            educational_explanation=(
                f"Simulation session stopped after {session.elapsed_seconds:.1f}s "
                f"({session.frames_processed_count} frames captured, {session.frames_dropped_count} dropped)."
            ),
            model_name="simulation_session_manager",
            model_version="v0.1",
            verification_status="system_verified",
        )
    )
    await db.commit()
    await db.refresh(session)
    return session


async def get_session_detail(
    db: AsyncSession, settings: Settings, session: SimulationSession
) -> SimulationSessionDetailResponse:
    frames_res = await db.execute(
        select(SimulationFrame)
        .where(SimulationFrame.session_id == session.id)
        .order_by(SimulationFrame.timestamp_seconds.desc(), SimulationFrame.frame_index.desc())
        .limit(30)
    )
    recent_frames = list(reversed(list(frames_res.scalars().all())))

    events_res = await db.execute(
        select(SimulationEvent)
        .where(SimulationEvent.session_id == session.id)
        .order_by(SimulationEvent.timestamp.asc(), SimulationEvent.created_at.asc())
    )
    events = list(events_res.scalars().all())
    evidence = build_evidence_summary(settings, session, recent_frames, events)
    return SimulationSessionDetailResponse(
        session=to_session_read(session),
        recent_frames=[to_sim_frame_read(f) for f in recent_frames],
        events=[to_sim_event_read(e) for e in events],
        evidence_summary=evidence,
    )


async def ingest_simulation_frame(
    db: AsyncSession,
    settings: Settings,
    session: SimulationSession,
    file: UploadFile,
    timestamp_seconds: float,
    client_dropped_delta: int = 0,
    simulate_slow_ms: int = 0,
) -> SimulationFrameIngestResponse:
    """Process a single sampled simulation frame with non-blocking drop policy."""
    if client_dropped_delta > 0:
        session.frames_dropped_count += client_dropped_delta
        session.frames_captured_count += client_dropped_delta

    if session.status != "active":
        await file.close()
        session.frames_dropped_count += 1
        session.frames_captured_count += 1
        await db.commit()
        await db.refresh(session)
        detail = await get_session_detail(db, settings, session)
        return SimulationFrameIngestResponse(
            accepted=False,
            dropped=True,
            drop_reason=f"Session is '{session.status}'; frame discarded cleanly.",
            frame=None,
            session=detail.session,
            evidence_summary=detail.evidence_summary,
        )

    lock = _get_session_lock(session.id)
    if lock.locked():
        # Backpressure drop policy: never queue behind slow processing
        await file.close()
        session.frames_dropped_count += 1
        session.frames_captured_count += 1
        await db.commit()
        await db.refresh(session)
        detail = await get_session_detail(db, settings, session)
        return SimulationFrameIngestResponse(
            accepted=False,
            dropped=True,
            drop_reason="processor_busy_drop_to_protect_preview",
            frame=None,
            session=detail.session,
            evidence_summary=detail.evidence_summary,
        )

    async with lock:
        start_t = time.perf_counter()
        raw = await file.read(MAX_SIM_FRAME_BYTES + 1)
        await file.close()
        if not raw or len(raw) > MAX_SIM_FRAME_BYTES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Sampled frame must be a non-empty JPEG/PNG image under 5 MiB.",
            )

        if simulate_slow_ms > 0:
            await asyncio.sleep(min(simulate_slow_ms, 2000) / 1000.0)

        def _decode_and_analyze():
            arr = np.frombuffer(raw, dtype=np.uint8)
            img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
            if img is None:
                return None, []
            h, w = img.shape[:2]
            markers = []
            if session.aruco_enabled:
                tracker = OpenCVArucoTracker()
                for det in tracker.detect_markers(img):
                    markers.append(
                        {
                            "marker_id": det.marker_id,
                            "dictionary": det.dictionary,
                            "center_normalized": det.center_normalized,
                            "corners_normalized": det.corners_normalized,
                            "calibrated_3d_pose": det.calibrated_3d_pose,
                        }
                    )
            return (w, h), markers

        dims, markers = await asyncio.to_thread(_decode_and_analyze)
        if dims is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unable to decode sampled image frame.",
            )

        width, height = dims
        inst_status = CheckpointInstrumentAdapter(settings).get_status()

        sim_frames_dir = settings.frames_dir / f"sim_{session.id}"
        sim_frames_dir.mkdir(parents=True, exist_ok=True)
        next_idx = session.frames_processed_count
        filename = f"sim_{next_idx:05d}.jpg"
        dest_path = sim_frames_dir / filename
        async with aiofiles.open(dest_path, "wb") as out_f:
            await out_f.write(raw)

        elapsed_ms = round((time.perf_counter() - start_t) * 1000.0, 2)
        frame_row = SimulationFrame(
            session_id=session.id,
            frame_index=next_idx,
            timestamp_seconds=round(timestamp_seconds, 3),
            storage_path=f"frames/sim_{session.id}/{filename}",
            width=width,
            height=height,
            processing_ms=elapsed_ms,
            aruco_markers=markers,
            instrument_status=inst_status.status,
        )
        db.add(frame_row)

        session.frames_captured_count += 1
        session.frames_processed_count += 1
        session.last_processing_ms = elapsed_ms

        if markers:
            db.add(
                SimulationEvent(
                    session_id=session.id,
                    timestamp=round(timestamp_seconds, 3),
                    event_type="aruco_marker_detected",
                    procedure=session.procedure_type,
                    observations=[{"kind": "aruco_2d", "markers": markers}],
                    educational_explanation=(
                        f"Detected {len(markers)} 2D ArUco marker(s) (uncalibrated image coordinates only)."
                    ),
                    evidence={"frame_index": next_idx, "processing_ms": elapsed_ms},
                    model_name="opencv_aruco_2d",
                    model_version="v0.1",
                    verification_status="system_verified",
                )
            )

        await db.commit()
        await db.refresh(frame_row)
        await db.refresh(session)

        # Enforce bounded frame retention to prevent unbounded disk/DB accumulation
        all_frames_res = await db.execute(
            select(SimulationFrame)
            .where(SimulationFrame.session_id == session.id)
            .order_by(SimulationFrame.frame_index.asc())
        )
        all_frames = list(all_frames_res.scalars().all())
        if len(all_frames) > MAX_RETAINED_FRAMES_PER_SESSION:
            to_prune = all_frames[: len(all_frames) - MAX_RETAINED_FRAMES_PER_SESSION]
            for old in to_prune:
                old_file = (settings.storage_path / old.storage_path).resolve()
                if settings.storage_path.resolve() in old_file.parents:
                    old_file.unlink(missing_ok=True)
                await db.delete(old)
            await db.commit()

        detail = await get_session_detail(db, settings, session)
        return SimulationFrameIngestResponse(
            accepted=True,
            dropped=False,
            frame=to_sim_frame_read(frame_row),
            session=detail.session,
            evidence_summary=detail.evidence_summary,
        )


async def get_sim_frame_file_or_404(
    db: AsyncSession, settings: Settings, session_id: str, frame_id: str
) -> Path:
    res = await db.execute(
        select(SimulationFrame).where(
            SimulationFrame.id == frame_id,
            SimulationFrame.session_id == session_id,
        )
    )
    frame = res.scalar_one_or_none()
    if frame is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Simulation frame not found.",
        )
    candidate = (settings.storage_path / frame.storage_path).resolve()
    if settings.storage_path.resolve() not in candidate.parents or not candidate.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Simulation frame image missing on disk.",
        )
    return candidate


async def create_session_note(
    db: AsyncSession, session: SimulationSession, payload: SimulationNoteCreate
) -> SimulationEvent:
    ev = SimulationEvent(
        session_id=session.id,
        timestamp=round(payload.timestamp, 3),
        event_type="study_note",
        procedure=session.procedure_type,
        observations=[{"kind": "student_note", "title": payload.title}]
        if payload.title
        else [],
        educational_explanation=payload.note.strip(),
        evidence={"source": "live_simulation_note"},
        model_name="manual_annotation",
        model_version="v0.1",
        verification_status="user_note",
    )
    db.add(ev)
    await db.commit()
    await db.refresh(ev)
    return ev


async def answer_simulation_question(
    db: AsyncSession,
    settings: Settings,
    session: SimulationSession,
    question: str,
    timestamp: float,
    use_ollama: bool = True,
) -> SimulationQuestionResponse:
    """Answer a student question during live simulation with strict 4-part evidence boundaries."""
    detail = await get_session_detail(db, settings, session)
    ev_summary = detail.evidence_summary

    raw_retrieved = await retrieve_knowledge(
        db,
        settings,
        query=question,
        procedure_type=session.procedure_type,
        limit=4,
    )
    retrieved = [
        rk
        for rk in raw_retrieved
        if rk.score >= MIN_QA_RELEVANCE_SCORE
        and _query_overlaps_chunk(question, f"{rk.chunk.title} {rk.chunk.content}")
    ]
    established_knowledge = [
        f"{rk.chunk.title}: {rk.chunk.content} [{rk.chunk.source_title}, {rk.chunk.page_or_section}]"
        for rk in retrieved
    ]

    uncertain = [
        "Live camera preview does not provide automated surgical phase or instrument classification without a validated checkpoint.",
        "Curriculum explanations describe general surgical education and do not describe what is occurring in your camera feed.",
    ]

    if not retrieved:
        uncertain.append(
            "No matching verified curriculum entry was found in the local knowledge base for this specific question."
        )
        fallback = (
            "I do not have verified curriculum material or visual inspection evidence to answer this "
            "specific question reliably."
        )
        summary, provider = fallback, GroundedTemplateAdapter.provider_name
    else:
        fallback = (
            f"Curriculum-guided explanation (live session timestamp {timestamp:.1f}s): "
            f"{retrieved[0].chunk.content}"
        )
        llm = OllamaLLMAdapter(settings) if use_ollama else GroundedTemplateAdapter()
        prompt = (
            f"Live simulation question at {timestamp:.1f}s: {question}\n"
            f"Evidence:\nFrame captured: {'; '.join(ev_summary.frame_captured)}\n"
            f"Frame inspected: {'; '.join(ev_summary.frame_inspected)}\n"
            f"Curriculum context:\n{format_knowledge_context(retrieved)}\n\n"
            "Answer clearly in 80-120 words as educational curriculum guidance; never claim to see the live camera feed."
        )
        summary, provider = await llm.generate_educational_text(
            INSTRUCTOR_SYSTEM_PROMPT, prompt, fallback
        )

    refs = [KnowledgeReference(**r) for r in _dedupe_references(retrieved)]
    return SimulationQuestionResponse(
        session_id=session.id,
        timestamp=timestamp,
        question=question,
        answer_summary=summary,
        frame_captured=ev_summary.frame_captured,
        frame_inspected=ev_summary.frame_inspected,
        ai_predictions=ev_summary.ai_predictions,
        educator_verified=ev_summary.educator_verified,
        established_medical_knowledge=established_knowledge,
        uncertain_or_unverified=uncertain,
        references=refs,
        llm_provider=provider,
        educational_disclaimer=EDUCATIONAL_DISCLAIMER,
    )


async def save_simulation_recording(
    db: AsyncSession,
    settings: Settings,
    session: SimulationSession,
    file: UploadFile,
) -> SimulationRecordingUploadResponse:
    """Persist an optional local browser recording into the Lesson Video pipeline."""
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Recording upload must include a filename.",
        )

    settings.ensure_storage_dirs()
    raw_ext = Path(file.filename).suffix.lower() or ".webm"
    if raw_ext not in (".webm", ".mp4", ".mov"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported recording format '{raw_ext}'. Expected .webm, .mp4, or .mov.",
        )

    video_id = str(uuid.uuid4())
    temp_path = settings.videos_dir / f".raw_{video_id}{raw_ext}"
    total_bytes = 0
    try:
        async with aiofiles.open(temp_path, "wb") as out_f:
            while chunk := await file.read(1024 * 1024):
                total_bytes += len(chunk)
                if total_bytes > MAX_RECORDING_BYTES:
                    raise HTTPException(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        detail="Recording exceeds 512 MB limit.",
                    )
                await out_f.write(chunk)
    except Exception:
        temp_path.unlink(missing_ok=True)
        raise
    finally:
        await file.close()

    if total_bytes == 0:
        temp_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded recording is empty.",
        )

    final_ext = ".mp4" if raw_ext == ".webm" else raw_ext
    stored_filename = f"{video_id}{final_ext}"
    final_path = settings.videos_dir / stored_filename
    content_type = "video/mp4" if final_ext == ".mp4" else "video/quicktime"

    ffmpeg_bin = resolve_ffmpeg_bin(settings)
    if raw_ext == ".webm" and ffmpeg_bin:
        def _transcode_webm() -> bool:
            cmd = [
                ffmpeg_bin,
                "-y",
                "-i",
                str(temp_path),
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-movflags",
                "+faststart",
                str(final_path),
            ]
            res = subprocess.run(cmd, capture_output=True, text=True, check=False)
            if res.returncode != 0 or not final_path.is_file() or final_path.stat().st_size == 0:
                return False
            return True

        ok = await asyncio.to_thread(_transcode_webm)
        if ok:
            temp_path.unlink(missing_ok=True)
        else:
            stored_filename = f"{video_id}.webm"
            final_path = settings.videos_dir / stored_filename
            temp_path.replace(final_path)
            content_type = "video/webm"
    else:
        temp_path.replace(final_path)

    file_size = final_path.stat().st_size
    video = Video(
        id=video_id,
        title=f"{session.title} (Simulation Recording)",
        procedure_type=session.procedure_type,
        description=session.notes or "Recorded live laparoscopic simulation session.",
        source_type="live_simulation",
        original_filename=f"sim_{session.id[:8]}{Path(stored_filename).suffix}",
        stored_filename=stored_filename,
        storage_path=f"videos/{stored_filename}",
        content_type=content_type,
        file_size_bytes=file_size,
        status="uploaded",
    )
    db.add(video)
    await db.commit()
    await db.refresh(video)

    # Run standard Milestone 2 FFmpeg processing on the saved simulation recording
    try:
        await processing_service.process_video(
            db=db,
            settings=settings,
            video=video,
            interval_seconds=2.0,
            max_frames=60,
        )
        await db.refresh(video)
    except Exception:
        pass

    # Copy manual simulation study notes onto the newly created Video timeline
    notes_res = await db.execute(
        select(SimulationEvent).where(
            SimulationEvent.session_id == session.id,
            SimulationEvent.verification_status == "user_note",
        )
    )
    for sim_note in notes_res.scalars().all():
        db.add(
            SurgicalEvent(
                video_id=video.id,
                session_id=f"session_{video.id[:8]}",
                timestamp=sim_note.timestamp,
                event_type="study_note",
                procedure=video.procedure_type,
                observations=sim_note.observations,
                educational_explanation=sim_note.educational_explanation,
                evidence={"source": "imported_from_live_simulation", "sim_session_id": session.id},
                model_name="manual_annotation",
                model_version="v0.1",
                verification_status="user_note",
            )
        )

    session.recorded_video_id = video.id
    await db.commit()
    await db.refresh(session)

    return SimulationRecordingUploadResponse(
        session=to_session_read(session),
        video_id=video.id,
        video_title=video.title,
        lesson_url=f"/lessons/{video.id}",
    )


async def delete_session(
    db: AsyncSession, settings: Settings, session: SimulationSession
) -> None:
    sim_frames_dir = (settings.frames_dir / f"sim_{session.id}").resolve()
    await db.delete(session)
    await db.commit()
    _SESSION_LOCKS.pop(session.id, None)
    if settings.storage_path.resolve() in sim_frames_dir.parents and sim_frames_dir.is_dir():
        shutil.rmtree(sim_frames_dir, ignore_errors=True)
