"""SQLAlchemy ORM model for generated lesson narration segments and audio paths."""

from datetime import datetime, timezone
import uuid

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class NarrationSegment(Base):
    """Synchronized educational lesson narration segment with optional offline TTS WAV audio."""

    __tablename__ = "narration_segments"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    video_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("videos.id", ondelete="CASCADE"), nullable=False, index=True
    )
    order_index: Mapped[int] = mapped_column(Integer, nullable=False)
    segment_type: Mapped[str] = mapped_column(
        String(60), nullable=False
    )  # before_video | during_video | after_phase | curriculum_stage | end_summary
    teaching_mode: Mapped[str] = mapped_column(
        String(40), nullable=False, default="curriculum_guided"
    )  # curriculum_guided | video_grounded
    is_video_timestamped: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    phase_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    timestamp: Mapped[float] = mapped_column(Float, nullable=False, default=0.0, index=True)
    duration_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    script_text: Mapped[str] = mapped_column(Text, nullable=False)
    recommended_pause: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    uncertainty_notice: Mapped[str | None] = mapped_column(Text, nullable=True)

    audio_path: Mapped[str | None] = mapped_column(String(512), nullable=True)
    tts_engine: Mapped[str | None] = mapped_column(String(60), nullable=True)
    llm_provider: Mapped[str] = mapped_column(String(80), nullable=False, default="grounded_template")
    verification_status: Mapped[str] = mapped_column(
        String(60), nullable=False, default="rag_grounded_educational"
    )
    references: Mapped[list] = mapped_column(JSON, nullable=False, default=list)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now
    )

    video = relationship("Video", back_populates="narrations")
