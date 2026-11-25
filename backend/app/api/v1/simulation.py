"""Live simulation session, decoupled frame ingestion, Q&A, and recording APIs."""

from fastapi import APIRouter, Depends, File, Form, Query, Response, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.database.session import get_db
from app.schemas.simulation import (
    SimulationEventRead,
    SimulationFrameIngestResponse,
    SimulationNoteCreate,
    SimulationQuestionRequest,
    SimulationQuestionResponse,
    SimulationRecordingUploadResponse,
    SimulationSessionCreate,
    SimulationSessionDetailResponse,
    SimulationSessionRead,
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


@router.post("/sessions/{session_id}/start", response_model=SimulationSessionRead)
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


@router.post("/sessions/{session_id}/resume", response_model=SimulationSessionRead)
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


@router.post("/sessions/{session_id}/frames", response_model=SimulationFrameIngestResponse)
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


@router.post("/sessions/{session_id}/ask", response_model=SimulationQuestionResponse)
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
