"""Health check endpoint reporting service, database, and runtime status."""

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.database.session import get_db
from app.schemas.health import HealthResponse
from app.video_processing.ffmpeg_service import resolve_ffmpeg_bin

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def health_check(
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> HealthResponse:
    """Verify API availability, database connectivity, and storage readiness."""
    db_status = "connected"
    try:
        await db.execute(text("SELECT 1"))
    except Exception:
        db_status = "error"

    storage_writable = False
    try:
        settings.ensure_storage_dirs()
        probe = settings.storage_path / ".health_probe"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink(missing_ok=True)
        storage_writable = True
    except OSError:
        storage_writable = False

    ffmpeg_available = resolve_ffmpeg_bin(settings) is not None
    overall_status = "ok" if db_status == "connected" and storage_writable else "degraded"

    return HealthResponse(
        status=overall_status,
        app_name=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
        database_status=db_status,
        storage_writable=storage_writable,
        ffmpeg_available=ffmpeg_available,
        educational_disclaimer=(
            "Educational and simulation-training use only. Not a clinical navigation system."
        ),
    )
