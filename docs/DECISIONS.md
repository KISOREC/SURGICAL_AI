# Technical Decisions — Surgical AI

## DEC-001: Python 3.12 Compatibility
- **Date:** 2026-11-24
- **Decision:** Target Python 3.11+ compatibility while running on the host's installed Python 3.12.9.
- **Reason:** Host environment has Python 3.12.9 (`py -0p` found no separate 3.11 runtime). Core Milestone 1 packages (`fastapi`, `uvicorn`, `sqlalchemy`, `pydantic`, `pytest`) fully support Python 3.12.

## DEC-002: Dual Database Support (SQLite Local Fallback + PostgreSQL/pgvector Target)
- **Date:** 2026-11-24
- **Decision:** Configure SQLAlchemy async engine to support `postgresql+asyncpg` (via `docker-compose.yml` with `pgvector/pgvector:pg16`) and default `.env.example` to `sqlite+aiosqlite:///./storage/surgical_ai.db` for immediate Milestone 1 local execution.
- **Reason:** Docker and PostgreSQL are not installed on the host yet. Using `aiosqlite` lets Milestone 1 run and pass tests immediately without blocking on Docker Desktop installation, while preserving full SQLAlchemy async compatibility for PostgreSQL + `pgvector` in Milestone 4.

## DEC-003: Virtual Environment and Storage Placement on `E:\`
- **Date:** 2026-11-24
- **Decision:** Place `backend/.venv`, uploaded videos, and future datasets/models strictly on `E:\Surgical-AI` and use `--no-cache-dir` for `pip` installs.
- **Reason:** Drive `C:\` had only ~4.3 GB free at project initialization (`E:\` had ~70.7 GB free).

## DEC-004: Deferred Heavyweight ML/CV Packages
- **Date:** 2026-11-24
- **Decision:** Defer installing `torch`, `ultralytics`, `faster-whisper`, `monai`, and `opencv-python` until their respective milestones (Milestones 2–4), starting Milestone 1 with core web, database, async file I/O, and testing dependencies.
- **Reason:** Keeps Milestone 1 lightweight, fast to reproduce, and avoids unnecessary disk consumption on a CPU-only laptop.

## DEC-005: HTTP Byte-Range Video Streaming
- **Date:** 2026-11-24
- **Decision:** Implement RFC 7233 `Range` / `206 Partial Content` streaming on `GET /api/v1/videos/{id}/stream` instead of buffering entire videos into memory.
- **Reason:** Surgical procedure videos can be hundreds of megabytes; chunked range streaming enables instant HTML5 seeking, playback speed changes, and low RAM overhead on 16 GB systems.
