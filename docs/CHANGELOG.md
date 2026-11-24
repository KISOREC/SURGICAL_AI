# Changelog — Surgical AI

All meaningful code, dependency, and documentation modifications are recorded here.

---

## [0.1.0-milestone1] — Milestone 1: Foundation

Date: 2026-11-24
Version: 0.1.0
Feature: Milestone 1 Foundation (Project scaffolding, FastAPI backend, video upload & HTTP Range playback, React TypeScript workspace)
Files created:
- Root: `.gitignore`, `.env.example`, `docker-compose.yml`, `README.md`, `models/README.md`
- Docs: `docs/AI_HANDOFF.md`, `docs/PROJECT_OVERVIEW.md`, `docs/ARCHITECTURE.md`, `docs/INSTALLATION.md`, `docs/CHANGELOG.md`, `docs/TASKS.md`, `docs/DECISIONS.md`, `docs/KNOWN_ISSUES.md`, `docs/DEPENDENCIES.md`, `docs/RESEARCH_REFERENCES.md`, `docs/DATASETS.md`
- Backend: `backend/requirements.txt`, `backend/requirements-dev.txt`, `backend/app/main.py`, `backend/app/core/config.py`, `backend/app/database/session.py`, `backend/app/models/video.py`, `backend/app/schemas/health.py`, `backend/app/schemas/video.py`, `backend/app/services/video_service.py`, `backend/app/api/v1/health.py`, `backend/app/api/v1/videos.py`, `backend/app/api/v1/router.py`, `backend/tests/test_api.py`
- Frontend: `frontend/package.json`, `frontend/package-lock.json`, `frontend/tsconfig.json`, `frontend/tsconfig.app.json`, `frontend/tsconfig.node.json`, `frontend/vite.config.ts`, `frontend/index.html`, `frontend/src/vite-env.d.ts`, `frontend/src/index.css`, `frontend/src/main.tsx`, `frontend/src/App.tsx`, `frontend/src/types/video.ts`, `frontend/src/lib/api.ts`, `frontend/src/stores/useLessonStore.ts`, `frontend/src/components/Layout.tsx`, `frontend/src/components/VideoUploadCard.tsx`, `frontend/src/video-player/SurgicalVideoPlayer.tsx`, `frontend/src/pages/LibraryPage.tsx`, `frontend/src/pages/LessonWorkspacePage.tsx`
Files modified:
- `backend/requirements.txt` (updated `sqlalchemy` to `sqlalchemy[asyncio]` to include `greenlet`)
Changes made:
- Initialized Git repository and modular directory tree.
- Implemented FastAPI backend with `/api/v1/health`, `/api/v1/videos/upload`, `/api/v1/videos`, `/api/v1/videos/{id}`, `/api/v1/videos/{id}/metadata`, `/api/v1/videos/{id}/stream` (HTTP 206 byte-range streaming), and `/api/v1/videos/{id}` DELETE.
- Implemented React + TypeScript + Vite + Tailwind student library and lesson workspace with HTML5 video player supporting play/pause, seek, ±10s skip, 0.5x–2x playback speed, duration display, mute, fullscreen, and automatic browser-detected dimension/duration metadata persistence.
Dependencies added or removed:
- Added Python Milestone 1 web/async-DB/test packages in `backend/.venv` (see `docs/DEPENDENCIES.md`).
- Added Frontend React/Vite/Tailwind/Router/Query/Zustand/Axios/Lucide packages in `frontend/node_modules` (see `docs/DEPENDENCIES.md`).
Reason for modification: Complete Milestone 1 deliverable (working local upload + playback application).
Testing performed:
- `E:\Surgical-AI\backend\.venv\Scripts\python.exe -m pytest E:\Surgical-AI\backend\tests -v`
- `npm --prefix E:\Surgical-AI\frontend run build`
- Live Uvicorn (`127.0.0.1:8000`) + Vite dev server (`127.0.0.1:5173`) startup and HTTP health/proxy verification.
Test results:
- `pytest`: 3 passed in 2.11s (`test_health_endpoint`, `test_video_upload_list_stream_metadata_and_delete`, `test_rejects_unsupported_extension_and_empty_file`).
- `npm run build`: TypeScript `tsc -b` + Vite production bundle succeeded in 8.36s.
- Live stack check: `GET http://127.0.0.1:8000/api/v1/health` and `GET http://127.0.0.1:5173/api/v1/health` returned `200 OK` (`status=ok`, `database_status=connected`, `storage_writable=true`); `GET http://127.0.0.1:5173/` returned `200 OK`.
Known issues:
- `ffmpeg` and `docker` are not yet installed on the host (`ffmpeg_available=false`).
- `C:\` drive had ~4.3 GB free at project start; keep `.venv`, storage, and caches on `E:\Surgical-AI`.
