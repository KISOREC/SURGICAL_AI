"""SQLAlchemy ORM model for cited medical knowledge chunks with pgvector/SQLite support."""

from datetime import datetime, timezone
import uuid

from pgvector.sqlalchemy import Vector
from sqlalchemy import DateTime, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.session import Base


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class KnowledgeChunk(Base):
    """Evidence-grounded medical knowledge chunk with bibliographic citation and embedding."""

    __tablename__ = "knowledge_chunks"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    slug: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    procedure_type: Mapped[str] = mapped_column(
        String(120), nullable=False, default="laparoscopic_cholecystectomy", index=True
    )
    phase_id: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)

    source_title: Mapped[str] = mapped_column(String(255), nullable=False)
    author: Mapped[str] = mapped_column(String(255), nullable=False)
    publication_or_edition: Mapped[str] = mapped_column(String(255), nullable=False)
    url_or_identifier: Mapped[str] = mapped_column(String(512), nullable=False)
    page_or_section: Mapped[str] = mapped_column(String(160), nullable=False)
    license: Mapped[str] = mapped_column(String(120), nullable=False)

    content: Mapped[str] = mapped_column(Text, nullable=False)
    embedding: Mapped[list[float]] = mapped_column(
        Vector(384).with_variant(JSON(), "sqlite"), nullable=False
    )
    educator_review_status: Mapped[str] = mapped_column(
        String(60), nullable=False, default="verified_educational_content"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now
    )
