"""SQLAlchemy ORM model for surgical education videos."""

from datetime import datetime, timezone
import uuid

from sqlalchemy import BigInteger, DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Video(Base):
    """Represents an uploaded surgical procedure or simulation video."""

    __tablename__ = "videos"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    procedure_type: Mapped[str] = mapped_column(
        String(120), nullable=False, default="laparoscopic_cholecystectomy"
    )
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_type: Mapped[str] = mapped_column(
        String(50), nullable=False, default="uploaded_video"
    )
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_filename: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    storage_path: Mapped[str] = mapped_column(String(512), nullable=False)
    content_type: Mapped[str] = mapped_column(String(100), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)

    duration_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    fps: Mapped[float | None] = mapped_column(Float, nullable=True)
    width: Mapped[int | None] = mapped_column(Integer, nullable=True)
    height: Mapped[int | None] = mapped_column(Integer, nullable=True)
    codec: Mapped[str | None] = mapped_column(String(64), nullable=True)
    thumbnail_path: Mapped[str | None] = mapped_column(String(512), nullable=True)
    frame_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    status: Mapped[str] = mapped_column(String(50), nullable=False, default="uploaded")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now, onupdate=_utc_now
    )

    frames = relationship(
        "ExtractedFrame",
        back_populates="video",
        cascade="all, delete-orphan",
        order_by="ExtractedFrame.timestamp_seconds",
    )
    events = relationship(
        "SurgicalEvent",
        back_populates="video",
        cascade="all, delete-orphan",
        order_by="SurgicalEvent.timestamp",
    )
    narrations = relationship(
        "NarrationSegment",
        back_populates="video",
        cascade="all, delete-orphan",
        order_by="NarrationSegment.order_index",
    )
    annotations = relationship(
        "VideoAnnotation",
        back_populates="video",
        cascade="all, delete-orphan",
        order_by="VideoAnnotation.timestamp",
    )
