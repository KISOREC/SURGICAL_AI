"""SQLAlchemy ORM models for extracted frames and structured surgical events."""

from datetime import datetime, timezone
import uuid

from sqlalchemy import DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class ExtractedFrame(Base):
    """Represents a timestamp-preserved frame sampled from a surgical video."""

    __tablename__ = "extracted_frames"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    video_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("videos.id", ondelete="CASCADE"), nullable=False, index=True
    )
    frame_index: Mapped[int] = mapped_column(Integer, nullable=False)
    timestamp_seconds: Mapped[float] = mapped_column(Float, nullable=False, index=True)
    storage_path: Mapped[str] = mapped_column(String(512), nullable=False)
    width: Mapped[int | None] = mapped_column(Integer, nullable=True)
    height: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now
    )

    video = relationship("Video", back_populates="frames")


class SurgicalEvent(Base):
    """Shared structured surgical event format across pipeline stages."""

    __tablename__ = "surgical_events"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    video_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("videos.id", ondelete="CASCADE"), nullable=False, index=True
    )
    session_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    timestamp: Mapped[float] = mapped_column(Float, nullable=False, index=True)
    duration_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    event_type: Mapped[str] = mapped_column(String(80), nullable=False)
    procedure: Mapped[str] = mapped_column(String(120), nullable=False)

    phase_label: Mapped[str | None] = mapped_column(String(120), nullable=True)
    phase_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)

    observations: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    anatomy: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    instruments: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    annotations: Mapped[list] = mapped_column(JSON, nullable=False, default=list)

    educational_explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    references: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    evidence: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    model_name: Mapped[str] = mapped_column(
        String(100), nullable=False, default="ffmpeg_video_processor"
    )
    model_version: Mapped[str] = mapped_column(String(40), nullable=False, default="v0.1")
    verification_status: Mapped[str] = mapped_column(
        String(40), nullable=False, default="unverified"
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now
    )

    video = relationship("Video", back_populates="events")
