"""SQLAlchemy ORM models for live simulation sessions, sampled frames, events, and narration."""

from datetime import datetime, timezone
import uuid

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class SimulationSession(Base):
    """Represents a live webcam or endoscopic simulator training session."""

    __tablename__ = "simulation_sessions"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    procedure_type: Mapped[str] = mapped_column(
        String(120), nullable=False, default="laparoscopic_cholecystectomy"
    )
    simulation_type: Mapped[str] = mapped_column(
        String(80), nullable=False, default="box_trainer"
    )  # box_trainer | webcam_skill_practice | aruco_calibration_rig | laparoscopic_simulator
    camera_label: Mapped[str | None] = mapped_column(String(255), nullable=True)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="created"
    )  # created | active | paused | completed

    sampling_fps: Mapped[float] = mapped_column(Float, nullable=False, default=1.5)
    aruco_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    drop_policy: Mapped[str] = mapped_column(
        String(64), nullable=False, default="drop_when_busy_keep_latest"
    )

    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    active_segment_started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    paused_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    elapsed_seconds: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    frames_captured_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    frames_processed_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    frames_dropped_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_processing_ms: Mapped[float | None] = mapped_column(Float, nullable=True)

    recorded_video_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("videos.id", ondelete="SET NULL"), nullable=True
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now, onupdate=_utc_now
    )

    frames = relationship(
        "SimulationFrame",
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="SimulationFrame.timestamp_seconds",
    )
    events = relationship(
        "SimulationEvent",
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="SimulationEvent.timestamp",
    )
    narration_segments = relationship(
        "SimulationNarrationSegment",
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="SimulationNarrationSegment.start_timestamp, SimulationNarrationSegment.order_index",
    )


class SimulationFrame(Base):
    """Sampled frame captured during a live simulation session."""

    __tablename__ = "simulation_frames"
    __table_args__ = (
        UniqueConstraint("session_id", "frame_index", name="uq_sim_frame_session_idx"),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    session_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("simulation_sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    frame_index: Mapped[int] = mapped_column(Integer, nullable=False)
    timestamp_seconds: Mapped[float] = mapped_column(Float, nullable=False, index=True)
    storage_path: Mapped[str] = mapped_column(String(512), nullable=False)
    content_hash: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    width: Mapped[int | None] = mapped_column(Integer, nullable=True)
    height: Mapped[int | None] = mapped_column(Integer, nullable=True)
    processing_ms: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    aruco_markers: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    instrument_status: Mapped[str] = mapped_column(
        String(64), nullable=False, default="checkpoint_required"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now
    )

    session = relationship("SimulationSession", back_populates="frames")


class SimulationEvent(Base):
    """Structured event recorded during live simulation (captured frames, markers, notes, bookmarks)."""

    __tablename__ = "simulation_events"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    session_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("simulation_sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    timestamp: Mapped[float] = mapped_column(Float, nullable=False, index=True)
    event_type: Mapped[str] = mapped_column(String(80), nullable=False)
    procedure: Mapped[str] = mapped_column(String(120), nullable=False)
    observations: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    instruments: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    educational_explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    evidence: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    model_name: Mapped[str] = mapped_column(String(100), nullable=False)
    model_version: Mapped[str] = mapped_column(String(40), nullable=False, default="v0.1")
    verification_status: Mapped[str] = mapped_column(
        String(40), nullable=False, default="system_verified"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now
    )

    session = relationship("SimulationSession", back_populates="events")


class SimulationNarrationSegment(Base):
    """Synchronized live instructor narration segment tied to the shared simulation clock."""

    __tablename__ = "simulation_narration_segments"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    session_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("simulation_sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    video_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("videos.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    order_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    curriculum_stage: Mapped[str | None] = mapped_column(String(120), nullable=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    script_text: Mapped[str] = mapped_column(Text, nullable=False)

    start_timestamp: Mapped[float] = mapped_column(Float, nullable=False, default=0.0, index=True)
    end_timestamp: Mapped[float | None] = mapped_column(Float, nullable=True)
    audio_duration_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    audio_path: Mapped[str | None] = mapped_column(String(512), nullable=True)
    tts_engine: Mapped[str | None] = mapped_column(String(60), nullable=True)
    tts_error: Mapped[str | None] = mapped_column(Text, nullable=True)

    teaching_mode: Mapped[str] = mapped_column(
        String(40), nullable=False, default="curriculum_guided"
    )
    source_references: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    evidence_classification: Mapped[str] = mapped_column(
        String(80), nullable=False, default="curriculum_guided_educational_explanation"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now
    )

    session = relationship("SimulationSession", back_populates="narration_segments")
