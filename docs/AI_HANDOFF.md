# AI Handoff — Persistent Project Memory

> **RULE:** Every AI coding agent MUST read this file before modifying code, and MUST update it after every meaningful task or before context ends.

## 1. Project Objective

Build **Surgical AI v0.1**, a local-first, open-source, CPU-compatible AI-powered surgical education and video understanding platform for MBBS students, medical educators, and simulation trainees. It transforms recorded surgical procedures and simulation videos into structured, narrated, visually annotated, evidence-grounded lessons. Strictly educational; never clinical navigation.

## 2. Current Development Stage

- **Active Milestone:** Milestone 1 — Foundation (**COMPLETED**)
- **Next Milestone:** Milestone 2 — Video Intelligence Foundation

## 3. Completed Features

- Modular repository directory structure and Git initialization.
- Living documentation and AI handoff system (`README.md`, `docs/*`).
- FastAPI backend (`backend/app/main.py`):
  - `GET /api/v1/health` (DB check, storage writability check, FFmpeg availability check, educational disclaimer).
  - `POST /api/v1/videos/upload` (chunked streaming upload for `.mp4` and `.mov`, size/extension validation).
  - `GET /api/v1/videos`, `GET /api/v1/videos/{id}`, `PATCH /api/v1/videos/{id}/metadata`, `DELETE /api/v1/videos/{id}`.
  - `GET`/`HEAD /api/v1/videos/{id}/stream` (RFC 7233 HTTP `206 Partial Content` byte-range streaming for seeking).
- React + TypeScript + Vite + Tailwind frontend (`frontend/`):
  - Educational safety disclaimer banner and live backend health status indicator (`Layout.tsx`).
  - Video upload form with progress bar (`VideoUploadCard.tsx`) and saved lesson library (`LibraryPage.tsx`).
  - Lesson workspace (`LessonWorkspacePage.tsx`) and interactive HTML5 player (`SurgicalVideoPlayer.tsx`) with play/pause, seek bar, ±10s skip, 0.5x–2x playback speed, duration display, mute, and fullscreen.
- Automated `pytest` suite (`3 passed`) and Vite TypeScript build verified.

## 4. Incomplete Features

- **Milestone 2:** FFmpeg installation & integration, metadata probing (FPS/duration/resolution), thumbnail generation, timestamped frame extraction, `SurgicalEvent` DB model, and interactive timeline UI.
- **Milestone 3:** Research repo audit (CAMMA, SurgFormer), dataset access evaluation, phase inference adapter, phase timeline.
- **Milestone 4:** PostgreSQL + pgvector setup, cited medical knowledge ingestion & RAG, AI surgical instructor workflow, offline TTS narration.
- **Milestone 5:** Normalized-coordinate visual annotation renderer (arrows, labels, boxes, zoom panels).
- **Milestone 6:** Experimental live webcam/simulator capture + optional ArUco tracking.
- **Milestone 7:** End-to-end validation, offline checks, educator review workflow, v0.1 release.

## 5. Exact Files Created

- Root: `.gitignore`, `.env.example`, `.env` (gitignored), `docker-compose.yml`, `README.md`, `models/README.md`
- Docs: `docs/AI_HANDOFF.md`, `docs/PROJECT_OVERVIEW.md`, `docs/ARCHITECTURE.md`, `docs/INSTALLATION.md`, `docs/CHANGELOG.md`, `docs/TASKS.md`, `docs/DECISIONS.md`, `docs/KNOWN_ISSUES.md`, `docs/DEPENDENCIES.md`, `docs/RESEARCH_REFERENCES.md`, `docs/DATASETS.md`
- Backend: `backend/requirements.txt`, `backend/requirements-dev.txt`, `backend/app/main.py`, `backend/app/core/config.py`, `backend/app/database/session.py`, `backend/app/models/video.py`, `backend/app/schemas/health.py`, `backend/app/schemas/video.py`, `backend/app/services/video_service.py`, `backend/app/api/v1/health.py`, `backend/app/api/v1/videos.py`, `backend/app/api/v1/router.py`, `backend/tests/test_api.py`
- Frontend: `frontend/package.json`, `frontend/package-lock.json`, `frontend/tsconfig.json`, `frontend/tsconfig.app.json`, `frontend/tsconfig.node.json`, `frontend/vite.config.ts`, `frontend/index.html`, `frontend/src/vite-env.d.ts`, `frontend/src/index.css`, `frontend/src/main.tsx`, `frontend/src/App.tsx`, `frontend/src/types/video.ts`, `frontend/src/lib/api.ts`, `frontend/src/stores/useLessonStore.ts`, `frontend/src/components/Layout.tsx`, `frontend/src/components/VideoUploadCard.tsx`, `frontend/src/video-player/SurgicalVideoPlayer.tsx`, `frontend/src/pages/LibraryPage.tsx`, `frontend/src/pages/LessonWorkspacePage.tsx`

## 6. Exact Files Modified

- `backend/requirements.txt` (added `[asyncio]` extra to `sqlalchemy` so `greenlet` installs cleanly).

## 7. Architecture Decisions

- **Modular monolith:** FastAPI backend + React/TypeScript SPA frontend.
- **Database dual-mode:** SQLAlchemy async engine targets PostgreSQL + `pgvector` (`docker-compose.yml`) and defaults to local SQLite (`aiosqlite`) so Milestone 1 runs without Docker.
- **CPU-first & disk-aware:** `C:\` had ~4.3 GB free at project start while `E:\` had ~70.7 GB free. `.venv`, storage, and caches must stay on `E:\Surgical-AI` (`--no-cache-dir` for `pip`).
- **Incremental dependencies:** Heavyweight ML/CV packages deferred until Milestones 2–4.

## 8. Installed Dependencies

- Backend venv: `E:\Surgical-AI\backend\.venv`
- Frontend packages: `E:\Surgical-AI\frontend\node_modules`

## 9. Dependency Versions

See [docs/DEPENDENCIES.md](DEPENDENCIES.md) for full verified `pip freeze` and `npm list --depth=0` versions (key packages: `fastapi==0.165.0`, `uvicorn==0.54.0`, `SQLAlchemy==2.1.9`, `pydantic==2.14.4`, `aiosqlite==0.22.1`, `asyncpg==0.32.0`, `alembic==1.20.1`, `pgvector==0.5.1`, `pytest==8.4.2`, `react@18.3.1`, `vite@6.4.6`, `tailwindcss@4.3.5`, `typescript@5.9.3`).

## 10. Commands That Successfully Worked

- `git init`
- `python -m venv E:\Surgical-AI\backend\.venv`
- `E:\Surgical-AI\backend\.venv\Scripts\python.exe -m pip install --no-cache-dir -r E:\Surgical-AI\backend\requirements.txt -r E:\Surgical-AI\backend\requirements-dev.txt`
- `E:\Surgical-AI\backend\.venv\Scripts\python.exe -m pytest E:\Surgical-AI\backend\tests -v` (`3 passed in 2.11s`, run outside restricted socket sandbox)
- `npm --prefix E:\Surgical-AI\frontend install`
- `npm --prefix E:\Surgical-AI\frontend run build` (`tsc -b && vite build`, built in 8.36s)
- Uvicorn (`127.0.0.1:8000`) + Vite (`127.0.0.1:5173`) live startup and health/proxy checks (`200 OK`).

## 11. Commands That Failed

- `ffmpeg -version`, `docker --version`, `nvidia-smi`, `psql`, `ollama` — not installed / not on `PATH`.
- `Get-CimInstance Win32_VideoController` — CIM access denied in shell.
- Running `pytest` inside restricted sandbox without network/loopback sockets hung in Python `asyncio` `socket._fallback_socketpair` (`ProactorEventLoop._make_self_pipe`). Running `pytest` with sandbox bypass enabled succeeded in 2.11s.

## 12. Current Application Startup Procedure

1. Backend (Terminal 1):
   ```powershell
   cd E:\Surgical-AI\backend
   .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
   ```
2. Frontend (Terminal 2):
   ```powershell
   cd E:\Surgical-AI\frontend
   npm run dev
   ```
3. Open `http://127.0.0.1:5173` (or `http://localhost:5173`).

## 13. Database Configuration

- Active local dev: `sqlite+aiosqlite:///E:/Surgical-AI/storage/surgical_ai.db` (configured automatically by `Settings.database_url` in `backend/app/core/config.py`).
- Future Postgres + pgvector target: `docker-compose.yml` (`pgvector/pgvector:pg16`).

## 14. Model Installation Status

- Phase recognition: Not installed (Milestone 3)
- Instrument detection: Not installed (Milestone 3/5/6)
- Embeddings / LLM / TTS: Not installed (Milestone 4)

## 15. Dataset Access Status

- Cholec80, CholecT50, TMVP-SurVideo, EgoSurgery documented in `docs/DATASETS.md`; none downloaded.

## 16. Model Checkpoints and Locations

- None downloaded yet.

## 17. Known Bugs

- See `docs/KNOWN_ISSUES.md` (FFmpeg missing for Milestone 2; Docker/Postgres not installed for Milestone 4; low free space on `C:\`).

## 18. Outstanding Tasks

- Milestone 2 through Milestone 7 (see `docs/TASKS.md`).

## 19. Next Recommended Action

Begin **Milestone 2 — Video Intelligence Foundation**:
1. Install FFmpeg (e.g., portable Windows build placed under `E:\tools\ffmpeg` or via `winget`, keeping `C:\` free space in mind) and verify `ffmpeg -version` & `ffprobe -version`.
2. Add Milestone 2 packages (`ffmpeg-python`, `opencv-python`, `pillow`, `numpy`) incrementally to `backend/requirements.txt`.
3. Implement `backend/app/video_processing/` (probe duration/FPS/resolution, generate thumbnails into `storage/thumbnails/`, extract timestamped frames into `storage/frames/`).
4. Add `SurgicalEvent` ORM model, schemas, and `/api/v1/videos/{id}/process` + `/api/v1/videos/{id}/events` endpoints.
5. Build `frontend/src/timeline/` interactive event timeline synchronized with `SurgicalVideoPlayer`.

## 20. Current Git Branch and Latest Commit

- Initial Milestone 1 commit on branch `main`/`master` (verify with `git log -1`).

## 21. Important Research References

- See `docs/RESEARCH_REFERENCES.md` (CAMMA Surgical-Phase-Recognition, SurgFormer, Surgical-Tool-Tracking, SciKit-Surgery, TAToo, EgoSurgery, MONAI).

## 22. Security and Licensing Concerns

- `.env`, `*.db`, `storage/videos/*`, and `node_modules/` are gitignored; never commit patient/private videos or credentials.
- Respect non-commercial licenses on CAMMA repositories and CholecT50 (`CC BY-NC-SA 4.0`); review Ultralytics AGPL-3.0 before integrating.

---

## Mandatory Continuation Prompt

"Continue development of Surgical AI from the existing project state.

First inspect README.md, docs/AI_HANDOFF.md, docs/CHANGELOG.md, docs/TASKS.md, docs/ARCHITECTURE.md and docs/KNOWN_ISSUES.md.

Inspect the actual source code and Git status.

Do not assume previous work is complete merely because it is described in documentation.

Verify the current implementation, identify the last completed task, inspect outstanding errors and continue from the documented next step.

Do not unnecessarily rewrite working components.

Preserve the established architecture and existing functionality.

Update all project documentation after every meaningful change.

Run relevant tests before reporting completion.

Never fabricate test results, completed features or model capabilities."
