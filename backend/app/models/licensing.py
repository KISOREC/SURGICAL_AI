"""SQLAlchemy ORM models for the server-side licensing & trial authority database."""

from datetime import datetime, timezone
import uuid

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class LicenseBase(DeclarativeBase):
    """Isolated ORM metadata for the server-side license & trial database."""


class InstallationTrial(LicenseBase):
    """Tracks persistent cumulative 10-hour trial allowance per installation."""

    __tablename__ = "installation_trials"

    installation_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="NOT_STARTED"
    )  # NOT_STARTED | ACTIVE | PAUSED | EXPIRED | ACTIVATED
    allowance_seconds: Mapped[int] = mapped_column(Integer, nullable=False, default=36000)
    consumed_seconds: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_heartbeat_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    paused_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expired_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    active_license_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("issued_licenses.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now, onupdate=_utc_now
    )


class IssuedLicense(LicenseBase):
    """Hashed activation keys issued by an authorized administrator."""

    __tablename__ = "issued_licenses"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    key_hash: Mapped[str] = mapped_column(String(128), nullable=False, unique=True, index=True)
    key_hint: Mapped[str] = mapped_column(String(32), nullable=False)
    plan_name: Mapped[str] = mapped_column(String(80), nullable=False, default="educator_pro")
    authorized_features: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="active"
    )  # active | revoked
    max_devices: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now
    )

    activations = relationship(
        "LicenseActivation",
        back_populates="license",
        cascade="all, delete-orphan",
    )


class LicenseActivation(LicenseBase):
    """Per-installation activation bindings enforcing device limits & transfer deactivation."""

    __tablename__ = "license_activations"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    license_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("issued_licenses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    installation_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    device_label: Mapped[str | None] = mapped_column(String(255), nullable=True)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    activated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now
    )
    deactivated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    license = relationship("IssuedLicense", back_populates="activations")


class LicenseAuditEvent(LicenseBase):
    """Immutable audit log of trial transitions, heartbeats, activations, failures, and revocations."""

    __tablename__ = "license_audit_events"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    event_type: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    installation_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    license_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    detail: Mapped[str] = mapped_column(Text, nullable=False)
    ip_hint: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now, index=True
    )
