"""Live simulation session, decoupled frame ingestion, narration sync, summary, Q&A, and recording APIs."""

from fastapi import APIRouter, Depends, File, Form, Query, Response, UploadFile, status
from fastapi.responses import FileResponse, PlainTextResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.database.session import get_db
from app.licensing.dependencies import require_feature
from app.schemas.simulation import (
    CurriculumStageDetail,
    SimulationEventRead,
    SimulationFrameIngestResponse,
    SimulationNarrationCreate,
    SimulationNarrationRead,
    SimulationNarrationTimestampUpdate,
    SimulationNoteCreate,
    SimulationQuestionRequest,
    SimulationQuestionResponse,
    SimulationRecordingUploadResponse,
    SimulationSessionCreate,
    SimulationSessionDetailResponse,
    SimulationSessionRead,
    SimulationSessionSummary,
    SimulationStatusOverview,
)
from app.services import simulation_service

router = APIRouter(prefix="/simulation", tags=["live-simulation"])


@router.get("/status", response_model=SimulationStatusOverview)
async def get_simulation_status(
    settings: Settings = Depends(get_settings),
) -> SimulationStatusOverview:
    """Return instrument adapter readiness, ArUco availability, and frame backpressure policy."""
    return simulation_service.get_simulation_status_overview(settings)


@router.get("/curriculum", response_model=list[CurriculumStageDetail])
async def get_simulation_curriculum(
    procedure_type: str = Query(default="laparoscopic_cholecystectomy"),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> list[CurriculumStageDetail]:
    """Return the 7-stage educational curriculum for live simulation instructor teaching."""
    return await simulation_service.build_curriculum_stage_guide(
        db, settings, procedure_type=procedure_type
    )


@router.get("/sessions", response_model=list[SimulationSessionRead])
async def list_simulation_sessions(
    db: AsyncSession = Depends(get_db),
) -> list[SimulationSessionRead]:
    sessions = await simulation_service.list_sessions(db)
    return [simulation_service.to_session_read(s) for s in sessions]


@router.post(
    "/sessions",
    response_model=SimulationSessionRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_feature("live_simulation"))],
)
async def create_simulation_session(
    payload: SimulationSessionCreate,
    db: AsyncSession = Depends(get_db),
) -> SimulationSessionRead:
    session = await simulation_service.create_session(db, payload)
    return simulation_service.to_session_read(session)


@router.get("/sessions/{session_id}", response_model=SimulationSessionDetailResponse)
async def get_simulation_session(
    session_id: str,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> SimulationSessionDetailResponse:
    session = await simulation_service.get_session_or_404(db, session_id)
    return await simulation_service.get_session_detail(db, settings, session)


@router.get("/sessions/{session_id}/summary", response_model=SimulationSessionSummary)
async def get_simulation_session_summary(
    session_id: str,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> SimulationSessionSummary:
    session = await simulation_service.get_session_or_404(db, session_id)
    return await simulation_service.build_session_summary(db, settings, session)


@router.post(
    "/sessions/{session_id}/start",
    response_model=SimulationSessionRead,
    dependencies=[Depends(require_feature("live_simulation"))],
)
async def start_simulation_session(
    session_id: str, db: AsyncSession = Depends(get_db)
) -> SimulationSessionRead:
    session = await simulation_service.get_session_or_404(db, session_id)
    updated = await simulation_service.start_session(db, session)
    return simulation_service.to_session_read(updated)


@router.post("/sessions/{session_id}/pause", response_model=SimulationSessionRead)
async def pause_simulation_session(
    session_id: str, db: AsyncSession = Depends(get_db)
) -> SimulationSessionRead:
    session = await simulation_service.get_session_or_404(db, session_id)
    updated = await simulation_service.pause_session(db, session)
    return simulation_service.to_session_read(updated)


@router.post(
    "/sessions/{session_id}/resume",
    response_model=SimulationSessionRead,
    dependencies=[Depends(require_feature("live_simulation"))],
)
async def resume_simulation_session(
    session_id: str, db: AsyncSession = Depends(get_db)
) -> SimulationSessionRead:
    session = await simulation_service.get_session_or_404(db, session_id)
    updated = await simulation_service.resume_session(db, session)
    return simulation_service.to_session_read(updated)


@router.post("/sessions/{session_id}/stop", response_model=SimulationSessionRead)
async def stop_simulation_session(
    session_id: str, db: AsyncSession = Depends(get_db)
) -> SimulationSessionRead:
    session = await simulation_service.get_session_or_404(db, session_id)
    updated = await simulation_service.stop_session(db, session)
    return simulation_service.to_session_read(updated)


@router.post(
    "/sessions/{session_id}/frames",
    response_model=SimulationFrameIngestResponse,
    dependencies=[Depends(require_feature("live_simulation"))],
)
async def ingest_simulation_frame(
    session_id: str,
    file: UploadFile = File(...),
    timestamp_seconds: float = Form(...),
    client_dropped_delta: int = Form(default=0),
    simulate_slow_ms: int = Query(default=0, ge=0, le=2000),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> SimulationFrameIngestResponse:
    """Ingest a low-FPS sampled camera frame without blocking live preview."""
    session = await simulation_service.get_session_or_404(db, session_id)
    return await simulation_service.ingest_simulation_frame(
        db=db,
        settings=settings,
        session=session,
        file=file,
        timestamp_seconds=timestamp_seconds,
        client_dropped_delta=client_dropped_delta,
        simulate_slow_ms=simulate_slow_ms,
    )


@router.get("/sessions/{session_id}/frames/{frame_id}/image")
async def get_simulation_frame_image(
    session_id: str,
    frame_id: str,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> FileResponse:
    frame_path = await simulation_service.get_sim_frame_file_or_404(
        db, settings, session_id, frame_id
    )
    return FileResponse(frame_path, media_type="image/jpeg")


@router.post(
    "/sessions/{session_id}/narration",
    response_model=SimulationNarrationRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_feature("live_narration"))],
)
async def create_simulation_narration(
    session_id: str,
    payload: SimulationNarrationCreate,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> SimulationNarrationRead:
    """Create & synthesize a synchronized live instructor narration segment on the session clock."""
    session = await simulation_service.get_session_or_404(db, session_id)
    seg = await simulation_service.create_live_narration_segment(
        db, settings, session, payload
    )
    return simulation_service.to_sim_narration_read(seg)


@router.patch(
    "/sessions/{session_id}/narration/{segment_id}",
    response_model=SimulationNarrationRead,
)
async def update_simulation_narration_timestamps(
    session_id: str,
    segment_id: str,
    payload: SimulationNarrationTimestampUpdate,
    db: AsyncSession = Depends(get_db),
) -> SimulationNarrationRead:
    await simulation_service.get_session_or_404(db, session_id)
    seg = await simulation_service.update_live_narration_timestamps(
        db, session_id, segment_id, payload
    )
    return simulation_service.to_sim_narration_read(seg)


@router.get("/sessions/{session_id}/narration/{segment_id}/audio")
async def get_simulation_narration_audio(
    session_id: str,
    segment_id: str,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> FileResponse:
    wav_path = await simulation_service.get_sim_narration_audio_or_404(
        db, settings, session_id, segment_id
    )
    return FileResponse(wav_path, media_type="audio/wav")


@router.get("/sessions/{session_id}/captions.vtt")
async def get_simulation_captions_vtt(
    session_id: str,
    db: AsyncSession = Depends(get_db),
) -> PlainTextResponse:
    session = await simulation_service.get_session_or_404(db, session_id)
    vtt = await simulation_service.build_simulation_captions_vtt(db, session)
    return PlainTextResponse(
        vtt,
        media_type="text/vtt",
        headers={
            "Content-Disposition": f'attachment; filename="simulation_{session_id[:8]}_captions.vtt"'
        },
    )


@router.get(
    "/sessions/{session_id}/export-combined",
    dependencies=[Depends(require_feature("combined_mp4_export"))],
)
async def export_combined_simulation(
    session_id: str,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> FileResponse:
    session = await simulation_service.get_session_or_404(db, session_id)
    out_path = await simulation_service.export_combined_simulation_video(
        db, settings, session
    )
    return FileResponse(
        out_path,
        media_type="video/mp4",
        filename=f"simulation_{session_id[:8]}_with_narration.mp4",
    )


@router.post(
    "/sessions/{session_id}/events",
    response_model=SimulationEventRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_simulation_note(
    session_id: str,
    payload: SimulationNoteCreate,
    db: AsyncSession = Depends(get_db),
) -> SimulationEventRead:
    session = await simulation_service.get_session_or_404(db, session_id)
    ev = await simulation_service.create_session_note(db, session, payload)
    return simulation_service.to_sim_event_read(ev)


@router.post(
    "/sessions/{session_id}/ask",
    response_model=SimulationQuestionResponse,
    dependencies=[Depends(require_feature("ai_qa"))],
)
async def ask_simulation_instructor(
    session_id: str,
    payload: SimulationQuestionRequest,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> SimulationQuestionResponse:
    session = await simulation_service.get_session_or_404(db, session_id)
    return await simulation_service.answer_simulation_question(
        db=db,
        settings=settings,
        session=session,
        question=payload.question,
        timestamp=payload.timestamp,
        use_ollama=payload.use_ollama,
    )


@router.post(
    "/sessions/{session_id}/recording",
    response_model=SimulationRecordingUploadResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_feature("simulation_recording"))],
)
async def upload_simulation_recording(
    session_id: str,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> SimulationRecordingUploadResponse:
    session = await simulation_service.get_session_or_404(db, session_id)
    return await simulation_service.save_simulation_recording(
        db, settings, session, file
    )


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_simulation_session(
    session_id: str,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> Response:
    session = await simulation_service.get_session_or_404(db, session_id)
    await simulation_service.delete_session(db, settings, session)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
