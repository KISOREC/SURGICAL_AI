"""Async database engine and session lifecycle management."""

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.core.config import get_settings


class Base(DeclarativeBase):
    """Base declarative class for all Surgical AI ORM models."""


def _create_engine() -> AsyncEngine:
    settings = get_settings()
    connect_args = {}
    if settings.database_url.startswith("sqlite"):
        connect_args["check_same_thread"] = False
    return create_async_engine(
        settings.database_url,
        echo=settings.debug,
        future=True,
        connect_args=connect_args,
    )


engine: AsyncEngine = _create_engine()
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


async def init_db() -> None:
    """Create database tables if they do not exist."""
    # Import models so metadata is registered before create_all.
    from sqlalchemy import text
    from app.models import annotation, event, knowledge, narration, simulation, video  # noqa: F401

    settings = get_settings()
    settings.ensure_storage_dirs()
    async with engine.begin() as conn:
        if settings.database_url.startswith("postgresql"):
            await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        await conn.run_sync(Base.metadata.create_all)
        if settings.database_url.startswith("sqlite"):
            cols_result = await conn.execute(text("PRAGMA table_info(videos)"))
            existing_cols = {row[1] for row in cols_result.fetchall()}
            migrations = {
                "codec": "ALTER TABLE videos ADD COLUMN codec VARCHAR(64)",
                "thumbnail_path": "ALTER TABLE videos ADD COLUMN thumbnail_path VARCHAR(512)",
                "frame_count": "ALTER TABLE videos ADD COLUMN frame_count INTEGER NOT NULL DEFAULT 0",
            }
            for col_name, ddl in migrations.items():
                if col_name not in existing_cols:
                    await conn.execute(text(ddl))
            nar_cols_result = await conn.execute(text("PRAGMA table_info(narration_segments)"))
            existing_nar_cols = {row[1] for row in nar_cols_result.fetchall()}
            nar_migrations = {
                "teaching_mode": "ALTER TABLE narration_segments ADD COLUMN teaching_mode VARCHAR(40) NOT NULL DEFAULT 'curriculum_guided'",
                "is_video_timestamped": "ALTER TABLE narration_segments ADD COLUMN is_video_timestamped BOOLEAN NOT NULL DEFAULT 0",
            }
            for col_name, ddl in nar_migrations.items():
                if col_name not in existing_nar_cols:
                    await conn.execute(text(ddl))
            sim_cols_result = await conn.execute(text("PRAGMA table_info(simulation_sessions)"))
            existing_sim_cols = {row[1] for row in sim_cols_result.fetchall()}
            if "simulation_type" not in existing_sim_cols:
                await conn.execute(
                    text(
                        "ALTER TABLE simulation_sessions ADD COLUMN simulation_type VARCHAR(80) NOT NULL DEFAULT 'box_trainer'"
                    )
                )
            sim_frame_cols = {
                row[1]
                for row in (await conn.execute(text("PRAGMA table_info(simulation_frames)"))).fetchall()
            }
            if "content_hash" not in sim_frame_cols:
                await conn.execute(
                    text("ALTER TABLE simulation_frames ADD COLUMN content_hash VARCHAR(64)")
                )


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency yielding an async database session."""
    async with AsyncSessionLocal() as session:
        yield session
