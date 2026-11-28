"""Real-database aggregated metrics and recent activity for the Overview dashboard."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import distinct, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.database.session import get_db
from app.models.event import SurgicalEvent
from app.models.narration import NarrationSegment
from app.models.simulation import SimulationSession
from app.models.video import Video
from app.phase_recognition.mstcn_adapter import MSTCNCheckpointAdapter
from app.schemas.simulation import SimulationSessionRead
from app.schemas.video import VideoRead
from app.services import simulation_service, video_service
from app.surgical_vision.instrument_adapter import CheckpointInstrumentAdapter
from app.video_processing.ffmpeg_service import resolve_ffmpeg_bin

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


class DashboardActivityItem(BaseModel):
    id: str
    kind: str
    title: str
    subtitle: str
    timestamp: datetime
    route: str


class DashboardSummaryResponse(BaseModel):
    uploaded_videos_count: int
    processed_videos_count: int
    available_lessons_count: int
    simulation_sessions_count: int
    completed_sessions_count: int
    recorded_simulations_count: int
    recent_videos: list[VideoRead]
    recent_simulations: list[SimulationSessionRead]
    recent_activity: list[DashboardActivityItem]
    system_capabilities: dict[str, bool]


@router.get("/summary", response_model=DashboardSummaryResponse)
async def get_dashboard_summary(
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> DashboardSummaryResponse:
    """Return real database counts, recent videos/simulations, and truthful capability flags."""
    uploaded_count = int((await db.execute(select(func.count(Video.id)))).scalar_one() or 0)
    processed_count = int(
        (
            await db.execute(
                select(func.count(Video.id)).where(Video.status == "processed")
            )
        ).scalar_one()
        or 0
    )
    lessons_count = int(
        (await db.execute(select(func.count(distinct(NarrationSegment.video_id))))).scalar_one()
        or 0
    )
    sim_count = int((await db.execute(select(func.count(SimulationSession.id)))).scalar_one() or 0)
    completed_sim_count = int(
        (
            await db.execute(
                select(func.count(SimulationSession.id)).where(
                    SimulationSession.status == "completed"
                )
            )
        ).scalar_one()
        or 0
    )
    recorded_sim_count = int(
        (
            await db.execute(
                select(func.count(SimulationSession.id)).where(
                    SimulationSession.recorded_video_id.is_not(None)
                )
            )
        ).scalar_one()
        or 0
    )

    vids_res = await db.execute(select(Video).order_by(Video.created_at.desc()).limit(6))
    recent_vid_models = list(vids_res.scalars().all())
    recent_videos = [video_service.to_video_read(v) for v in recent_vid_models]

    sims_res = await db.execute(
        select(SimulationSession).order_by(SimulationSession.created_at.desc()).limit(6)
    )
    recent_sim_models = list(sims_res.scalars().all())
    recent_simulations = [simulation_service.to_session_read(s) for s in recent_sim_models]

    notes_res = await db.execute(
        select(SurgicalEvent)
        .where(SurgicalEvent.verification_status == "user_note")
        .order_by(SurgicalEvent.created_at.desc())
        .limit(4)
    )
    recent_notes = list(notes_res.scalars().all())

    activity: list[DashboardActivityItem] = []
    for v in recent_vid_models[:4]:
        activity.append(
            DashboardActivityItem(
                id=f"vid-{v.id}",
                kind="video",
                title=v.title,
                subtitle=f"{v.procedure_type.replace('_', ' ')} • {v.status}",
                timestamp=v.created_at,
                route=f"/lessons/{v.id}",
            )
        )
    for s in recent_sim_models[:4]:
        activity.append(
            DashboardActivityItem(
                id=f"sim-{s.id}",
                kind="simulation",
                title=s.title,
                subtitle=f"Simulation • {s.status} ({s.frames_captured_count} frames)",
                timestamp=s.updated_at or s.created_at,
                route=f"/lessons/{s.recorded_video_id}"
                if s.recorded_video_id
                else "/simulation",
            )
        )
    for ev in recent_notes:
        activity.append(
            DashboardActivityItem(
                id=f"note-{ev.id}",
                kind="note",
                title="Study Note Added",
                subtitle=(ev.educational_explanation or "")[:90],
                timestamp=ev.created_at,
                route=f"/lessons/{ev.video_id}",
            )
        )

    activity.sort(key=lambda item: item.timestamp, reverse=True)

    phase_ready = MSTCNCheckpointAdapter(settings).get_status().ready
    inst_ready = CheckpointInstrumentAdapter(settings).get_status().ready

    return DashboardSummaryResponse(
        uploaded_videos_count=uploaded_count,
        processed_videos_count=processed_count,
        available_lessons_count=lessons_count,
        simulation_sessions_count=sim_count,
        completed_sessions_count=completed_sim_count + lessons_count,
        recorded_simulations_count=recorded_sim_count,
        recent_videos=recent_videos,
        recent_simulations=recent_simulations,
        recent_activity=activity[:8],
        system_capabilities={
            "ffmpeg_available": resolve_ffmpeg_bin(settings) is not None,
            "phase_model_ready": phase_ready,
            "instrument_model_ready": inst_ready,
        },
    )
