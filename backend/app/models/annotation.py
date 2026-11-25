"""SQLAlchemy ORM model for timestamped normalized-coordinate visual annotations."""

from datetime import datetime, timezone
import uuid

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class VideoAnnotation(Base):
    """Timestamp-synchronized visual overlay or non-spatial educational callout."""

    __tablename__ = "video_annotations"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    video_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("videos.id", ondelete="CASCADE"), nullable=False, index=True
    )
    timestamp: Mapped[float] = mapped_column(Float, nullable=False, index=True)
    duration: Mapped[float] = mapped_column(Float, nullable=False, default=5.0)

    annotation_type: Mapped[str] = mapped_column(
        String(40), nullable=False
    )  # arrow | label | box | outline | zoom_panel | callout
    category: Mapped[str] = mapped_column(
        String(40), nullable=False, default="region"
    )  # anatomy | instrument | region | safety_callout

    target_x: Mapped[float | None] = mapped_column(Float, nullable=True)
    target_y: Mapped[float | None] = mapped_column(Float, nullable=True)
    target_w: Mapped[float | None] = mapped_column(Float, nullable=True)
    target_h: Mapped[float | None] = mapped_column(Float, nullable=True)
    outline_points: Mapped[list | None] = mapped_column(JSON, nullable=True)

    label: Mapped[str] = mapped_column(String(200), nullable=False)
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)

    source: Mapped[str] = mapped_column(
        String(60), nullable=False, default="verified_annotation"
    )  # cv_detection | segmentation | verified_annotation | educator_callout
    model_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)

    dim_background: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    zoom_factor: Mapped[float] = mapped_column(Float, nullable=False, default=2.0)
    freeze_frame: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now
    )

    video = relationship("Video", back_populates="annotations")
