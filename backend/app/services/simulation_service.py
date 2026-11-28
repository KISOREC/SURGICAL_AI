"""Live simulation session management, bounded frame processing, live narration sync, summary, Q&A, and recording handoff."""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import hashlib
from pathlib import Path
import shutil
import subprocess
import time
import uuid

import aiofiles
import cv2
import numpy as np
from fastapi import HTTPException, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.medical_knowledge.retriever import retrieve_knowledge
from app.models.annotation import VideoAnnotation
from app.models.event import SurgicalEvent
from app.models.simulation import (
    SimulationEvent,
    SimulationFrame,
    SimulationNarrationSegment,
    SimulationSession,
)
from app.models.video import Video
from app.narration.tts_engine import TTSEngineError, get_tts_adapter
from app.phase_recognition.taxonomy import CHOLEC80_PHASES, PHASE_BY_ID
from app.schemas.instructor import KnowledgeReference
from app.schemas.simulation import (
    CurriculumStageDetail,
    SimulationEventRead,
    SimulationEvidenceSummary,
    SimulationFrameIngestResponse,
    SimulationFrameRead,
    SimulationNarrationCreate,
    SimulationNarrationRead,
    SimulationNarrationTimestampUpdate,
    SimulationNoteCreate,
    SimulationQuestionResponse,
    SimulationRecordingUploadResponse,
    SimulationSessionCreate,
    SimulationSessionDetailResponse,
    SimulationSessionRead,
    SimulationSessionSummary,
    SimulationStatusOverview,
    VideoSimulationSyncResponse,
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

MAX_RETAINED_FRAMES_PER_SESSION = 360  # Up to 3 FPS x 120s without unbounded accumulation
RECENT_FRAMES_RETURN_LIMIT = 120
MAX_SIM_FRAME_BYTES = 5 * 1024 * 1024  # 5 MiB per sampled JPEG frame
MAX_RECORDING_BYTES = 512 * 1024 * 1024  # 512 MiB cap for local browser recordings

_SESSION_LOCKS: dict[str, asyncio.Lock] = {}

STAGE_METADATA: dict[str, dict[str, object]] = {
    "preparation": {
        "anatomy": ["Anterior abdominal wall", "Falciform ligament", "Gallbladder fundus", "Subhepatic space"],
        "instruments": ["Laparoscope (30-degree angled camera)", "Atraumatic grasping forceps", "Trocar ports"],
        "why_it_matters": "Safe trocar entry, camera orientation, and atraumatic fundal retraction establish the visual corridor before any deep dissection begins.",
        "terminology": ["Pneumoperitoneum", "Laparoscopic triangulation", "Fundal cephalad traction"],
        "questions": [
            "Why does cephalad traction on the fundus open the subhepatic corridor?",
            "What landmarks orient the 30-degree laparoscope at initial inspection?",
        ],
    },
    "calot_triangle_dissection": {
        "anatomy": ["Hepatocystic (Calot) triangle", "Cystic duct", "Cystic artery", "Common hepatic duct", "Cystic plate", "Rouviere's sulcus"],
        "instruments": ["Maryland dissector", "Atraumatic grasper", "Monopolar L-hook"],
        "why_it_matters": "Clearing fat and fibrous tissue in the hepatocystic triangle above Rouviere's sulcus is essential to verify the Critical View of Safety and avoid common bile duct misidentification.",
        "terminology": ["Hepatocystic triangle vs. Calot's original triangle", "Critical View of Safety (CVS)", "Lateral-inferior infundibular traction"],
        "questions": [
            "What three criteria define the Critical View of Safety?",
            "How does hepatocystic triangle superior border differ from Calot's original 1891 triangle?",
        ],
    },
    "clipping_cutting": {
        "anatomy": ["Cystic duct (isolated)", "Cystic artery (isolated)", "Gallbladder infundibulum"],
        "instruments": ["Endoscopic clip applier", "Laparoscopic endoshears (scissors)", "Atraumatic grasper"],
        "why_it_matters": "Irreversible ductal or arterial division may occur only after confirming only two tubular structures enter the gallbladder; premature clipping causes major biliary/vascular injury.",
        "terminology": ["Proximal and distal clip placement", "Zero-thermal cold division", "Critical View double-check"],
        "questions": [
            "Why are cold laparoscopic scissors preferred over monopolar energy near the cystic duct?",
            "What structures must be unequivocally traced to the gallbladder wall before clipping?",
        ],
    },
    "gallbladder_dissection": {
        "anatomy": ["Cystic plate (liver bed)", "Gallbladder serosa", "Retrograde dissection plane"],
        "instruments": ["Monopolar L-hook", "Spatula coagulator", "Atraumatic grasper"],
        "why_it_matters": "Staying in the avascular subserosal plane on the cystic plate minimizes hepatic parenchyma bleeding, gallbladder perforation, and stone spillage.",
        "terminology": ["Retrograde (infundibulum-to-fundus) dissection", "Cystic plate plane", "Traction-countertraction"],
        "questions": [
            "Why is avoiding deep entry into hepatic parenchyma critical during bed dissection?",
            "How does continuous countertraction expose the subserosal plane?",
        ],
    },
    "gallbladder_packaging": {
        "anatomy": ["Divided gallbladder specimen", "Right upper quadrant subhepatic space"],
        "instruments": ["Endoscopic specimen retrieval bag", "Grasping forceps"],
        "why_it_matters": "Securing the resected gallbladder inside a retrieval bag prevents bile or gallstone contamination of peritoneal planes and port-site tissues.",
        "terminology": ["Endobag containment", "Port-site contamination prevention", "Direct visual deployment"],
        "questions": [
            "Why must the specimen bag remain completely within laparoscopic camera view while loading?",
            "What risks arise if gallstones spill freely in the peritoneal cavity?",
        ],
    },
    "cleaning_coagulation": {
        "anatomy": ["Gallbladder fossa (liver bed)", "Clipped cystic duct & artery stumps", "Subhepatic Morison pouch"],
        "instruments": ["Suction-irrigator", "Monopolar hook / bipolar forceps"],
        "why_it_matters": "Final irrigation and low-energy inspection verify secure clip seating, bile-leak absence, and meticulous hemostasis before desufflation.",
        "terminology": ["Pneumoperitoneum hemostasis check", "Suction-irrigation", "Subhepatic inspection"],
        "questions": [
            "Why should bleeding be checked both under insufflation pressure and as pressure lowers?",
            "What two stumps require deliberate visual inspection for bile or blood oozing?",
        ],
    },
    "gallbladder_retraction": {
        "anatomy": ["Umbilical / epigastric fascial defect", "Abdominal wall port layers"],
        "instruments": ["Retrieval bag drawstring", "Fascial closure needle/sutures", "Laparoscope"],
        "why_it_matters": "Controlled specimen extraction under direct vision prevents fascial entrapment and reduces port-site hernia or wound infection risk.",
        "terminology": ["Visualized port extraction", "Pneumoperitoneum evacuation", "Fascial port closure"],
        "questions": [
            "Why are trocars removed under direct camera visualization at completion?",
            "Which trocar sites typically require fascial closure to prevent incisional hernia?",
        ],
    },
}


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
        simulation_type=getattr(session, "simulation_type", "box_trainer") or "box_trainer",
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


def to_sim_narration_read(seg: SimulationNarrationSegment) -> SimulationNarrationRead:
    return SimulationNarrationRead(
        id=seg.id,
        session_id=seg.session_id,
        video_id=seg.video_id,
        order_index=seg.order_index,
        curriculum_stage=seg.curriculum_stage,
        title=seg.title,
        script_text=seg.script_text,
        start_timestamp=seg.start_timestamp,
        end_timestamp=seg.end_timestamp,
        audio_duration_seconds=seg.audio_duration_seconds,
        audio_url=(
            f"/api/v1/simulation/sessions/{seg.session_id}/narration/{seg.id}/audio"
            if seg.audio_path
            else None
        ),
        tts_engine=seg.tts_engine,
        tts_error=seg.tts_error,
        teaching_mode=seg.teaching_mode,
        source_references=seg.source_references or [],
        evidence_classification=seg.evidence_classification,
        created_at=seg.created_at,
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
            f"at {MAX_RETAINED_FRAMES_PER_SESSION} frames per session with duplicate-hash prevention."
        ),
        default_sampling_fps=1.5,
        max_sampling_fps=5.0,
        max_retained_frames=MAX_RETAINED_FRAMES_PER_SESSION,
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
            "Frame capture confirms raw pixel availability only; no surgical phase or anatomy is inferred."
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
                f"#{latest_frame.frame_index} at {latest_frame.timestamp_seconds:.2f}s and found 2D marker ID(s): {', '.join(ids)} (experimental uncalibrated 2D only)."
            )
        else:
            frame_inspected.append(
                f"OpenCV ArUco detector inspected frame #{latest_frame.frame_index} at "
                f"{latest_frame.timestamp_seconds:.2f}s: 0 markers detected."
            )
    if not inst_status.ready:
        frame_inspected.append(
            "Instrument Detection Unavailable: surgical instrument & anatomy detector did NOT inspect frames (checkpoint_required)."
        )

    ai_predictions = [
        f"Instrument Detection Unavailable ({inst_status.status}): {inst_status.reason}"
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


async def build_curriculum_stage_guide(
    db: AsyncSession, settings: Settings, procedure_type: str = "laparoscopic_cholecystectomy"
) -> list[CurriculumStageDetail]:
    """Return the structured 7-stage educational curriculum for Live Simulation Mode."""
    items: list[CurriculumStageDetail] = []
    for idx, phase_def in enumerate(CHOLEC80_PHASES):
        meta = STAGE_METADATA.get(phase_def.id, {})
        rk = await retrieve_knowledge(
            db,
            settings,
            query=f"{phase_def.display_name} anatomy instruments purpose terminology",
            procedure_type=procedure_type,
            phase_id=phase_def.id,
            limit=2,
        )
        refs = _dedupe_references(rk)
        items.append(
            CurriculumStageDetail(
                stage_index=idx + 1,
                id=phase_def.id,
                display_name=phase_def.display_name,
                what_it_covers=phase_def.educational_summary,
                why_it_matters=str(meta.get("why_it_matters", phase_def.educational_summary)),
                relevant_anatomy=list(meta.get("anatomy", [])),  # type: ignore[arg-type]
                relevant_instruments=list(meta.get("instruments", [])),  # type: ignore[arg-type]
                key_terminology=list(meta.get("terminology", [])),  # type: ignore[arg-type]
                learning_questions=list(meta.get("questions", [])),  # type: ignore[arg-type]
                references=refs,
                teaching_mode="curriculum_guided",
                non_visual_notice=(
                    "Curriculum-guided educational reference only — this instructor does not see or interpret live webcam activity."
                ),
            )
        )
    return items


async def build_session_summary(
    db: AsyncSession, settings: Settings, session: SimulationSession
) -> SimulationSessionSummary:
    """Compile an honest post-session educational summary (no clinical competency score)."""
    frames_res = await db.execute(
        select(SimulationFrame).where(SimulationFrame.session_id == session.id)
    )
    all_frames = list(frames_res.scalars().all())
    events_res = await db.execute(
        select(SimulationEvent)
        .where(SimulationEvent.session_id == session.id)
        .order_by(SimulationEvent.timestamp.asc())
    )
    all_events = list(events_res.scalars().all())
    nar_res = await db.execute(
        select(SimulationNarrationSegment)
        .where(SimulationNarrationSegment.session_id == session.id)
        .order_by(SimulationNarrationSegment.start_timestamp.asc(), SimulationNarrationSegment.order_index.asc())
    )
    nar_segs = list(nar_res.scalars().all())

    marker_ids: set[int] = set()
    aruco_events_count = 0
    for f in all_frames:
        for m in f.aruco_markers or []:
            if "marker_id" in m:
                marker_ids.add(int(m["marker_id"]))
    for ev in all_events:
        if ev.event_type == "aruco_marker_detected":
            aruco_events_count += 1

    notes = [
        {
            "id": ev.id,
            "timestamp": ev.timestamp,
            "kind": ev.event_type,
            "title": (ev.observations[0].get("title") if ev.observations else None),
            "note": ev.educational_explanation,
        }
        for ev in all_events
        if ev.verification_status == "user_note"
    ]

    educator_anns: list[dict] = []
    if session.recorded_video_id:
        ann_res = await db.execute(
            select(VideoAnnotation)
            .where(VideoAnnotation.video_id == session.recorded_video_id)
            .order_by(VideoAnnotation.timestamp.asc())
        )
        for a in ann_res.scalars().all():
            educator_anns.append(
                {
                    "id": a.id,
                    "timestamp": a.timestamp,
                    "type": a.type,
                    "category": a.category,
                    "label": a.label,
                    "source": a.source,
                }
            )

    inst_status = CheckpointInstrumentAdapter(settings).get_status()
    ai_summary = (
        f"Instrument Detection Unavailable ({inst_status.status}): {inst_status.reason}"
        if not inst_status.ready
        else f"Active model {inst_status.adapter_name} ({inst_status.model_version})"
    )

    stages_covered = list(
        dict.fromkeys(
            seg.title for seg in nar_segs if seg.curriculum_stage
        )
    )
    total_nar_sec = round(
        sum(
            max(0.0, (seg.end_timestamp - seg.start_timestamp))
            if seg.end_timestamp is not None
            else (seg.audio_duration_seconds or 0.0)
            for seg in nar_segs
        ),
        2,
    )

    duration = _compute_live_elapsed(session)
    learning_summary = (
        f"Completed simulation session '{session.title}' ({session.simulation_type.replace('_', ' ')}) "
        f"focusing on {session.procedure_type.replace('_', ' ')} for {duration:.1f}s. "
        f"Captured {session.frames_processed_count} sampled frame(s) ({session.frames_dropped_count} dropped via backpressure), "
        f"recorded {len(notes)} student note(s)/bookmark(s), and delivered {len(nar_segs)} curriculum-guided narration segment(s)."
    )

    unavailable = []
    if not inst_status.ready:
        unavailable.append("Automated surgical instrument detection (checkpoint_required)")
    unavailable.append("Automated live surgical phase recognition (checkpoint_required)")
    if not session.aruco_enabled:
        unavailable.append("Experimental 2D ArUco tracking (disabled in session config)")

    limitations = [
        "Educational and simulation practice only; never valid for clinical navigation or supervision.",
        "Curriculum explanations reflect textbook medical knowledge, not visual interpretation of live camera feeds.",
        "2D ArUco tracking reports uncalibrated pixel coordinates only (3D pose requires checkerboard intrinsics).",
    ]

    return SimulationSessionSummary(
        session_id=session.id,
        title=session.title,
        procedure_type=session.procedure_type,
        simulation_type=getattr(session, "simulation_type", "box_trainer") or "box_trainer",
        duration_seconds=duration,
        started_at=session.started_at,
        ended_at=session.ended_at,
        frames_captured_count=session.frames_captured_count,
        frames_processed_count=session.frames_processed_count,
        frames_dropped_count=session.frames_dropped_count,
        sampling_fps=session.sampling_fps,
        aruco_enabled=session.aruco_enabled,
        detected_marker_ids=sorted(marker_ids),
        aruco_detection_events_count=aruco_events_count,
        ai_predictions_summary=ai_summary,
        student_notes=notes,
        educator_annotations=educator_anns,
        narration_segments_count=len(nar_segs),
        total_narrated_seconds=total_nar_sec,
        curriculum_stages_covered=stages_covered,
        educational_learning_summary=learning_summary,
        known_limitations=limitations,
        unavailable_features=unavailable,
    )


async def create_session(
    db: AsyncSession, payload: SimulationSessionCreate
) -> SimulationSession:
    session = SimulationSession(
        title=payload.title.strip() or "Laparoscopic Simulation Practice",
        procedure_type=payload.procedure_type.strip() or "laparoscopic_cholecystectomy",
        simulation_type=payload.simulation_type.strip() or "box_trainer",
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
        .limit(RECENT_FRAMES_RETURN_LIMIT)
    )
    recent_frames = list(reversed(list(frames_res.scalars().all())))

    events_res = await db.execute(
        select(SimulationEvent)
        .where(SimulationEvent.session_id == session.id)
        .order_by(SimulationEvent.timestamp.asc(), SimulationEvent.created_at.asc())
    )
    events = list(events_res.scalars().all())

    nar_res = await db.execute(
        select(SimulationNarrationSegment)
        .where(SimulationNarrationSegment.session_id == session.id)
        .order_by(
            SimulationNarrationSegment.start_timestamp.asc(),
            SimulationNarrationSegment.order_index.asc(),
        )
    )
    narration_segments = [to_sim_narration_read(seg) for seg in nar_res.scalars().all()]

    evidence = build_evidence_summary(settings, session, recent_frames, events)
    summary = (
        await build_session_summary(db, settings, session)
        if session.status == "completed"
        else None
    )
    return SimulationSessionDetailResponse(
        session=to_session_read(session),
        recent_frames=[to_sim_frame_read(f) for f in recent_frames],
        events=[to_sim_event_read(e) for e in events],
        narration_segments=narration_segments,
        evidence_summary=evidence,
        summary=summary,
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
    """Process a single sampled simulation frame with non-blocking drop policy and duplicate prevention."""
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

        frame_hash = hashlib.sha256(raw).hexdigest()
        rounded_ts = round(max(0.0, timestamp_seconds), 3)

        # Duplicate-frame prevention: prevent identical repeated burst uploads at the same timestamp
        dup_res = await db.execute(
            select(SimulationFrame)
            .where(
                SimulationFrame.session_id == session.id,
                SimulationFrame.content_hash == frame_hash,
                func.abs(SimulationFrame.timestamp_seconds - rounded_ts) < 0.08,
            )
            .limit(1)
        )
        if dup_res.scalar_one_or_none() is not None:
            session.frames_dropped_count += 1
            session.frames_captured_count += 1
            await db.commit()
            await db.refresh(session)
            detail = await get_session_detail(db, settings, session)
            return SimulationFrameIngestResponse(
                accepted=False,
                dropped=True,
                drop_reason="duplicate_frame_prevented",
                frame=None,
                session=detail.session,
                evidence_summary=detail.evidence_summary,
            )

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

        max_idx_res = await db.execute(
            select(func.max(SimulationFrame.frame_index)).where(
                SimulationFrame.session_id == session.id
            )
        )
        current_max = max_idx_res.scalar_one_or_none()
        next_idx = (current_max + 1) if current_max is not None else 0

        sim_frames_dir = settings.frames_dir / f"sim_{session.id}"
        filename = f"sim_{next_idx:05d}.jpg"
        dest_path = sim_frames_dir / filename
        try:
            sim_frames_dir.mkdir(parents=True, exist_ok=True)
            async with aiofiles.open(dest_path, "wb") as out_f:
                await out_f.write(raw)
        except OSError as exc:
            raise HTTPException(
                status_code=status.HTTP_507_INSUFFICIENT_STORAGE,
                detail=f"Failed to persist sampled simulation frame to local storage: {exc}",
            ) from exc

        elapsed_ms = round((time.perf_counter() - start_t) * 1000.0, 2)
        frame_row = SimulationFrame(
            session_id=session.id,
            frame_index=next_idx,
            timestamp_seconds=rounded_ts,
            storage_path=f"frames/sim_{session.id}/{filename}",
            content_hash=frame_hash,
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
                    timestamp=rounded_ts,
                    event_type="aruco_marker_detected",
                    procedure=session.procedure_type,
                    observations=[{"kind": "aruco_2d", "markers": markers}],
                    educational_explanation=(
                        f"Detected {len(markers)} 2D ArUco marker(s) (experimental uncalibrated 2D only)."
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
        event_type=payload.kind,
        procedure=session.procedure_type,
        observations=[{"kind": payload.kind, "title": payload.title}]
        if payload.title
        else [{"kind": payload.kind}],
        educational_explanation=payload.note.strip(),
        evidence={"source": f"live_simulation_{payload.kind}"},
        model_name="manual_annotation",
        model_version="v0.1",
        verification_status="user_note",
    )
    db.add(ev)
    await db.commit()
    await db.refresh(ev)
    return ev


async def create_live_narration_segment(
    db: AsyncSession,
    settings: Settings,
    session: SimulationSession,
    payload: SimulationNarrationCreate,
) -> SimulationNarrationSegment:
    """Synthesize and persist a synchronized live instructor narration segment at simulation timestamps."""
    count_res = await db.execute(
        select(func.count(SimulationNarrationSegment.id)).where(
            SimulationNarrationSegment.session_id == session.id
        )
    )
    order_idx = int(count_res.scalar_one() or 0)

    stage_id = payload.curriculum_stage
    phase_def = PHASE_BY_ID.get(stage_id) if stage_id else None
    meta = STAGE_METADATA.get(stage_id or "", {})

    rk = await retrieve_knowledge(
        db,
        settings,
        query=(
            f"{phase_def.display_name} anatomy instruments"
            if phase_def
            else payload.custom_text or session.procedure_type
        ),
        procedure_type=session.procedure_type,
        phase_id=stage_id if phase_def else None,
        limit=2,
    )
    refs = _dedupe_references(rk)

    if payload.custom_text and payload.custom_text.strip():
        title = f"Instructor Response @ {payload.start_timestamp:.1f}s"
        script_text = payload.custom_text.strip()
    elif phase_def is not None:
        title = f"Stage {phase_def.index + 1}: {phase_def.display_name}"
        anatomy_list = ", ".join(meta.get("anatomy", [])[:3])  # type: ignore[index]
        inst_list = ", ".join(meta.get("instruments", [])[:3])  # type: ignore[index]
        why = str(meta.get("why_it_matters", ""))
        script_text = (
            f"Curriculum Guide — Stage {phase_def.index + 1}: {phase_def.display_name}. "
            f"{phase_def.educational_summary} "
            f"Key anatomy: {anatomy_list}. Common instruments: {inst_list}. "
            f"Educational rationale: {why} "
            "Remember: this curriculum explanation does not describe your live camera view."
        )
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide either a valid curriculum_stage or custom_text.",
        )

    audio_rel: str | None = None
    audio_dur: float | None = None
    tts_engine_used: str | None = None
    tts_err: str | None = None

    if payload.synthesize_audio:
        sim_nar_dir = settings.narration_dir / f"sim_{session.id}"
        wav_filename = f"seg_{order_idx:03d}.wav"
        wav_path = sim_nar_dir / wav_filename
        try:
            adapter = get_tts_adapter(settings.tts_engine)
            audio_dur = await asyncio.to_thread(
                adapter.synthesize_to_wav,
                script_text,
                wav_path,
                settings.tts_rate_wpm,
            )
            audio_rel = f"narration/sim_{session.id}/{wav_filename}"
            tts_engine_used = adapter.engine_name
        except TTSEngineError as exc:
            tts_err = str(exc)

    end_ts = payload.end_timestamp
    if end_ts is None:
        estimated = audio_dur if audio_dur is not None else max(3.0, round(len(script_text.split()) / 2.5, 2))
        end_ts = round(payload.start_timestamp + estimated, 3)

    seg = SimulationNarrationSegment(
        session_id=session.id,
        video_id=session.recorded_video_id,
        order_index=order_idx,
        curriculum_stage=stage_id,
        title=title,
        script_text=script_text,
        start_timestamp=round(payload.start_timestamp, 3),
        end_timestamp=round(end_ts, 3),
        audio_duration_seconds=audio_dur,
        audio_path=audio_rel,
        tts_engine=tts_engine_used,
        tts_error=tts_err,
        teaching_mode=payload.teaching_mode,
        source_references=refs,
        evidence_classification="curriculum_guided_educational_explanation",
    )
    db.add(seg)
    db.add(
        SimulationEvent(
            session_id=session.id,
            timestamp=round(payload.start_timestamp, 3),
            event_type="live_narration",
            procedure=session.procedure_type,
            observations=[
                {
                    "kind": "live_narration",
                    "curriculum_stage": stage_id,
                    "title": title,
                    "start_timestamp": round(payload.start_timestamp, 3),
                    "end_timestamp": round(end_ts, 3),
                }
            ],
            educational_explanation=script_text,
            evidence={"source": "live_simulation_instructor", "audio_recorded": bool(audio_rel)},
            model_name=tts_engine_used or "text_only_instructor",
            model_version="v0.1",
            verification_status="curriculum_guided",
        )
    )
    await db.commit()
    await db.refresh(seg)
    return seg


async def update_live_narration_timestamps(
    db: AsyncSession,
    session_id: str,
    segment_id: str,
    payload: SimulationNarrationTimestampUpdate,
) -> SimulationNarrationSegment:
    res = await db.execute(
        select(SimulationNarrationSegment).where(
            SimulationNarrationSegment.id == segment_id,
            SimulationNarrationSegment.session_id == session_id,
        )
    )
    seg = res.scalar_one_or_none()
    if seg is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Simulation narration segment not found.",
        )
    if payload.start_timestamp is not None:
        seg.start_timestamp = round(payload.start_timestamp, 3)
    seg.end_timestamp = round(max(seg.start_timestamp, payload.end_timestamp), 3)
    await db.commit()
    await db.refresh(seg)
    return seg


async def get_sim_narration_audio_or_404(
    db: AsyncSession, settings: Settings, session_id: str, segment_id: str
) -> Path:
    res = await db.execute(
        select(SimulationNarrationSegment).where(
            SimulationNarrationSegment.id == segment_id,
            SimulationNarrationSegment.session_id == session_id,
        )
    )
    seg = res.scalar_one_or_none()
    if seg is None or not seg.audio_path:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Narration audio file was not generated for this segment.",
        )
    candidate = (settings.storage_path / seg.audio_path).resolve()
    if settings.storage_path.resolve() not in candidate.parents or not candidate.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Narration audio WAV missing from local storage.",
        )
    return candidate


def _format_vtt_ts(seconds: float) -> str:
    ms_total = max(0, int(round(seconds * 1000)))
    hrs = ms_total // 3600000
    mins = (ms_total % 3600000) // 60000
    secs = (ms_total % 60000) // 1000
    ms = ms_total % 1000
    return f"{hrs:02d}:{mins:02d}:{secs:02d}.{ms:03d}"


async def build_simulation_captions_vtt(
    db: AsyncSession, session: SimulationSession
) -> str:
    res = await db.execute(
        select(SimulationNarrationSegment)
        .where(SimulationNarrationSegment.session_id == session.id)
        .order_by(SimulationNarrationSegment.start_timestamp.asc(), SimulationNarrationSegment.order_index.asc())
    )
    segs = list(res.scalars().all())
    lines = ["WEBVTT", f"NOTE Surgical AI Simulation Captions — {session.title}", ""]
    for idx, seg in enumerate(segs, start=1):
        start = seg.start_timestamp
        end = seg.end_timestamp if seg.end_timestamp is not None else (start + (seg.audio_duration_seconds or 4.0))
        if end <= start:
            end = start + 2.0
        lines.append(str(idx))
        lines.append(f"{_format_vtt_ts(start)} --> {_format_vtt_ts(end)}")
        lines.append(f"[{seg.title}] {seg.script_text}")
        lines.append("")
    return "\n".join(lines)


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
        "Instrument Detection Unavailable without a validated checkpoint; live camera frames are not automatically classified.",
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
    """Persist an optional local browser recording into Video pipeline without altering original stream & linking synced narration."""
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
    temp_transcode_path = settings.videos_dir / f".transcode_{video_id}.mp4.tmp"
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
                "-f",
                "mp4",
                str(temp_transcode_path),
            ]
            try:
                res = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    check=False,
                    timeout=180.0,
                )
            except subprocess.TimeoutExpired:
                temp_transcode_path.unlink(missing_ok=True)
                return False
            if (
                res.returncode == 0
                and temp_transcode_path.is_file()
                and temp_transcode_path.stat().st_size > 0
            ):
                temp_transcode_path.replace(final_path)
                return True
            temp_transcode_path.unlink(missing_ok=True)
            return False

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
        description=session.notes or "Recorded live laparoscopic simulation session (original camera video preserved).",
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
                event_type=sim_note.event_type,
                procedure=video.procedure_type,
                observations=sim_note.observations,
                educational_explanation=sim_note.educational_explanation,
                evidence={"source": "imported_from_live_simulation", "sim_session_id": session.id},
                model_name="manual_annotation",
                model_version="v0.1",
                verification_status="user_note",
            )
        )

    nar_res = await db.execute(
        select(SimulationNarrationSegment).where(
            SimulationNarrationSegment.session_id == session.id
        )
    )
    nar_segs = list(nar_res.scalars().all())
    for seg in nar_segs:
        seg.video_id = video.id

    session.recorded_video_id = video.id
    await db.commit()
    await db.refresh(session)

    return SimulationRecordingUploadResponse(
        session=to_session_read(session),
        video_id=video.id,
        video_title=video.title,
        lesson_url=f"/lessons/{video.id}",
        narration_segments_linked=len(nar_segs),
    )


async def get_video_simulation_sync(
    db: AsyncSession, settings: Settings, video: Video
) -> VideoSimulationSyncResponse:
    """Return preserved live-simulation narration track & session summary for Post-Session Learning Mode."""
    sess_res = await db.execute(
        select(SimulationSession).where(SimulationSession.recorded_video_id == video.id)
    )
    session = sess_res.scalar_one_or_none()
    if session is None:
        return VideoSimulationSyncResponse(is_live_simulation_recording=False)

    nar_res = await db.execute(
        select(SimulationNarrationSegment)
        .where(SimulationNarrationSegment.session_id == session.id)
        .order_by(
            SimulationNarrationSegment.start_timestamp.asc(),
            SimulationNarrationSegment.order_index.asc(),
        )
    )
    nar_segs = [to_sim_narration_read(s) for s in nar_res.scalars().all()]
    summary = await build_session_summary(db, settings, session)

    return VideoSimulationSyncResponse(
        is_live_simulation_recording=True,
        session=to_session_read(session),
        narration_segments=nar_segs,
        summary=summary,
        captions_vtt_url=f"/api/v1/simulation/sessions/{session.id}/captions.vtt",
        combined_export_url=f"/api/v1/simulation/sessions/{session.id}/export-combined",
    )


async def export_combined_simulation_video(
    db: AsyncSession, settings: Settings, session: SimulationSession
) -> Path:
    """Create a separate combined MP4 (original video + delayed instructor narration + soft captions) without altering original."""
    if not session.recorded_video_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No recorded simulation video is attached to this session yet.",
        )
    vid_res = await db.execute(select(Video).where(Video.id == session.recorded_video_id))
    video = vid_res.scalar_one_or_none()
    if video is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recorded video not found.")
    orig_path = (settings.storage_path / video.storage_path).resolve()
    if settings.storage_path.resolve() not in orig_path.parents or not orig_path.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Original video file missing.")

    ffmpeg_bin = resolve_ffmpeg_bin(settings)
    if not ffmpeg_bin:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="FFmpeg binary unavailable for combined export.",
        )

    nar_res = await db.execute(
        select(SimulationNarrationSegment)
        .where(SimulationNarrationSegment.session_id == session.id)
        .order_by(SimulationNarrationSegment.start_timestamp.asc())
    )
    audio_segs = []
    for seg in nar_res.scalars().all():
        if seg.audio_path:
            p = (settings.storage_path / seg.audio_path).resolve()
            if p.is_file():
                audio_segs.append((seg, p))

    export_dir = settings.videos_dir / "exports"
    export_dir.mkdir(parents=True, exist_ok=True)
    vtt_path = export_dir / f"sim_{session.id}_captions.vtt"
    out_path = export_dir / f"sim_{session.id}_combined.mp4"
    tmp_out_path = export_dir / f".tmp_sim_{session.id}_combined.mp4"

    vtt_text = await build_simulation_captions_vtt(db, session)
    vtt_path.write_text(vtt_text, encoding="utf-8")

    def _run_export() -> bool:
        cmd: list[str] = [ffmpeg_bin, "-y", "-i", str(orig_path)]
        for _seg, wav_p in audio_segs:
            cmd.extend(["-i", str(wav_p)])
        sub_input_idx = 1 + len(audio_segs)
        cmd.extend(["-i", str(vtt_path)])

        if audio_segs:
            filter_parts: list[str] = []
            mix_labels: list[str] = []
            for idx, (seg, _wav_p) in enumerate(audio_segs):
                in_idx = idx + 1
                delay_ms = max(0, int(round(seg.start_timestamp * 1000)))
                lbl = f"a{idx}"
                filter_parts.append(f"[{in_idx}:a]adelay={delay_ms}|{delay_ms}[{lbl}]")
                mix_labels.append(f"[{lbl}]")
            filter_complex = ";".join(filter_parts) + f";{''.join(mix_labels)}amix=inputs={len(audio_segs)}:normalize=0[aout]"
            cmd.extend(
                [
                    "-filter_complex",
                    filter_complex,
                    "-map",
                    "0:v:0",
                    "-map",
                    "[aout]",
                    "-map",
                    f"{sub_input_idx}:s:0",
                    "-c:v",
                    "libx264",
                    "-preset",
                    "veryfast",
                    "-pix_fmt",
                    "yuv420p",
                    "-c:a",
                    "aac",
                    "-c:s",
                    "mov_text",
                    "-shortest",
                    "-movflags",
                    "+faststart",
                    "-f",
                    "mp4",
                    str(tmp_out_path),
                ]
            )
        else:
            cmd.extend(
                [
                    "-map",
                    "0:v:0",
                    "-map",
                    f"{sub_input_idx}:s:0",
                    "-c:v",
                    "libx264",
                    "-preset",
                    "veryfast",
                    "-pix_fmt",
                    "yuv420p",
                    "-c:s",
                    "mov_text",
                    "-movflags",
                    "+faststart",
                    "-f",
                    "mp4",
                    str(tmp_out_path),
                ]
            )

        try:
            res = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=False,
                timeout=300.0,
            )
        except subprocess.TimeoutExpired:
            tmp_out_path.unlink(missing_ok=True)
            return False
        if res.returncode == 0 and tmp_out_path.is_file() and tmp_out_path.stat().st_size > 0:
            tmp_out_path.replace(out_path)
            return True
        tmp_out_path.unlink(missing_ok=True)
        return False

    ok = await asyncio.to_thread(_run_export)
    if not ok:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Combined simulation export failed; original recording remains intact.",
        )
    return out_path


async def delete_session(
    db: AsyncSession, settings: Settings, session: SimulationSession
) -> None:
    sim_frames_dir = (settings.frames_dir / f"sim_{session.id}").resolve()
    sim_nar_dir = (settings.narration_dir / f"sim_{session.id}").resolve()
    export_dir = (settings.videos_dir / "exports").resolve()
    export_files = [
        export_dir / f"sim_{session.id}_captions.vtt",
        export_dir / f"sim_{session.id}_combined.mp4",
        export_dir / f".tmp_sim_{session.id}_combined.mp4",
    ]
    await db.delete(session)
    await db.commit()
    _SESSION_LOCKS.pop(session.id, None)
    storage_root = settings.storage_path.resolve()
    for d in (sim_frames_dir, sim_nar_dir):
        if storage_root in d.parents and d.is_dir():
            shutil.rmtree(d, ignore_errors=True)
    for f in export_files:
        if storage_root in f.parents and f.is_file():
            f.unlink(missing_ok=True)
