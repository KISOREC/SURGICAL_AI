"""Isolated async SQLAlchemy session management for the License Authority database."""

from __future__ import annotations

from typing import AsyncGenerator

from fastapi import Depends
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import Settings, get_settings
from app.models.licensing import LicenseBase

_ENGINES: dict[str, tuple[AsyncEngine, async_sessionmaker[AsyncSession]]] = {}
_INITIALIZED_URLS: set[str] = set()


def get_license_session_factory(
    settings: Settings,
) -> tuple[AsyncEngine, async_sessionmaker[AsyncSession]]:
    url = settings.resolved_license_database_url
    cached = _ENGINES.get(url)
    if cached is None:
        connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
        engine = create_async_engine(url, echo=False, future=True, connect_args=connect_args)
        factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
        cached = (engine, factory)
        _ENGINES[url] = cached
    return cached


async def ensure_license_db_initialized(settings: Settings) -> None:
    settings.ensure_storage_dirs()
    url = settings.resolved_license_database_url
    if url in _INITIALIZED_URLS:
        return
    engine, _factory = get_license_session_factory(settings)
    async with engine.begin() as conn:
        await conn.run_sync(LicenseBase.metadata.create_all)
    _INITIALIZED_URLS.add(url)


async def dispose_all_license_engines() -> None:
    for engine, _factory in list(_ENGINES.values()):
        await engine.dispose()
    _ENGINES.clear()
    _INITIALIZED_URLS.clear()


async def get_license_db(
    settings: Settings = Depends(get_settings),
) -> AsyncGenerator[AsyncSession, None]:
    await ensure_license_db_initialized(settings)
    _engine, factory = get_license_session_factory(settings)
    async with factory() as session:
        yield session
