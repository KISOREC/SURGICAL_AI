# AI Handoff — Persistent Project Memory

> **RULE:** Every AI coding agent MUST read this file before modifying code, and MUST update it after every meaningful task or before context ends.

## 1. Project Objective

Build **Surgical AI v0.1**, a local-first, open-source, CPU-compatible AI-powered surgical education and video understanding platform for MBBS students, medical educators, and simulation trainees. It transforms recorded surgical procedures and simulation videos into structured, narrated, visually annotated, evidence-grounded lessons. Strictly educational; never clinical navigation.

## 2. Current Development Stage

- **Active Milestone:** Milestone 2 — Video Intelligence Foundation (**COMPLETED**)
- **Next Milestone:** Milestone 3 — Surgical Phase Recognition

## 3. Completed Features

- **Milestone 1 — Foundation:**
  - Modular repository structure, Git repo (`master`), living documentation (`README.md`, `docs/*`).
  - FastAPI backend (`GET /api/v1/health`, video upload/list/detail/metadata/delete, HTTP `206` byte-range streaming).
  - React + TypeScript + Vite + Tailwind frontend (library, upload card, lesson workspace, HTML5 player).
- **Milestone 2 — Video Intelligence Foundation:**
  - Portable FFmpeg & FFprobe `9.1-essentials_build` installed at `E:\tools\ffmpeg\` and auto-detected by `backend/app/video_processing/ffmpeg_service.py`.
  - Video processing pipeline (`POST /api/v1/videos/{id}/process`): `ffprobe` metadata probing (`duration_seconds`, `fps`, `width`, `height`, `codec`), JPEG thumbnail generation (`GET /api/v1/videos/{id}/thumbnail`), and timestamped frame extraction preserving FFmpeg `pts_time` (`GET /api/v1/videos/{id}/frames`, `GET /api/v1/videos/{id}/frames/{frame_id}/image`).
  - Structured surgical event storage (`ExtractedFrame` and `SurgicalEvent` ORM models) and event API (`GET`/`POST`/`DELETE /api/v1/videos/{id}/events`), preserving manual user notes across automated reprocessing.
  - Frontend `SurgicalTimeline` (`frontend/src/timeline/SurgicalTimeline.tsx`): interactive timeline track with frame ticks & event markers, extracted frame strip, timestamped study notes, structured event log, and player seek sync.

## 4. Incomplete Features

- **Milestone 3:** Research repo inspection (CAMMA, SurgFormer), dataset access evaluation, model-independent phase inference adapter, phase timeline visualization.
- **Milestone 4:** PostgreSQL + pgvector setup, cited medical knowledge ingestion & RAG, AI surgical instructor workflow, offline TTS narration.
- **Milestone 5:** Normalized-coordinate visual annotation renderer (arrows, labels, boxes, zoom panels).
- **Milestone 6:** Experimental live webcam/simulator capture + optional ArUco tracking.
- **Milestone 7:** End-to-end validation, offline checks, educator review workflow, v0.1 release.

## 5. Exact Files Created

- Milestone 1: See `docs/CHANGELOG.md` `[0.1.0-milestone1]`.
- Milestone 2:
  - `backend/app/models/event.py`
  - `backend/app/schemas/event.py`
  - `backend/app/video_processing/ffmpeg_service.py`
  - `backend/app/services/processing_service.py`
  - `backend/app/api/v1/events.py`
  - `frontend/src/timeline/SurgicalTimeline.tsx`

## 6. Exact Files Modified

- Milestone 2: `.env.example`, `backend/requirements.txt`, `backend/app/core/config.py`, `backend/app/database/session.py`, `backend/app/models/video.py`, `backend/app/schemas/video.py`, `backend/app/services/video_service.py`, `backend/app/api/v1/health.py`, `backend/app/api/v1/videos.py`, `backend/app/api/v1/router.py`, `backend/tests/test_api.py`, `frontend/src/types/video.ts`, `frontend/src/lib/api.ts`, `frontend/src/stores/useLessonStore.ts`, `frontend/src/video-player/SurgicalVideoPlayer.tsx`, `frontend/src/pages/LibraryPage.tsx`, `frontend/src/pages/LessonWorkspacePage.tsx`, `docs/*`.

## 7. Architecture Decisions

- **Modular monolith:** FastAPI backend + React/TypeScript SPA frontend.
- **Database dual-mode:** SQLAlchemy async engine targets PostgreSQL + `pgvector` (`docker-compose.yml`) and defaults to local SQLite (`aiosqlite`) with incremental column migration in `init_db()`.
- **CPU-first & disk-aware:** `C:\` had ~4.3 GB free at project start while `E:\` had ~70.7 GB free. `.venv`, `E:\tools\ffmpeg`, storage, and caches stay on `E:\` (`--no-cache-dir` for `pip`).
- **True frame timestamps:** Frame extraction uses FFmpeg single-pass `fps=...,showinfo` and parses decoded `pts_time` rather than estimating timestamps.
- **No fabricated AI predictions:** Milestone 2 records only `system_verified` FFmpeg ingestion/frame events and `user_note` bookmarks.

## 8. Installed Dependencies

- Backend venv: `E:\Surgical-AI\backend\.venv`
- Frontend packages: `E:\Surgical-AI\frontend\node_modules`
- External binary: `E:\tools\ffmpeg\ffmpeg.exe` & `ffprobe.exe` (`9.1-essentials_build-www.gyan.dev`)

## 9. Dependency Versions

See [docs/DEPENDENCIES.md](DEPENDENCIES.md) for full verified versions (`fastapi==0.165.0`, `uvicorn==0.54.0`, `SQLAlchemy==2.1.9`, `opencv-python==5.1.0.95`, `numpy==2.5.5`, `pillow==13.0.0`, `ffmpeg-python==0.2.0`, `pytest==8.4.2`, `react@18.3.1`, `vite@6.4.6`, `tailwindcss@4.3.5`).

## 10. Commands That Successfully Worked

- `E:\Surgical-AI\backend\.venv\Scripts\python.exe -m pip install --no-cache-dir ffmpeg-python opencv-python numpy pillow`
- `E:\tools\ffmpeg\ffmpeg.exe -version` & `ffprobe.exe -version`
- `E:\Surgical-AI\backend\.venv\Scripts\python.exe -m pytest E:\Surgical-AI\backend\tests -v` (`4 passed in 3.69s`, run with `BypassSandbox: true` due to Windows asyncio socketpair restriction in sandbox)
- `npm --prefix E:\Surgical-AI\frontend run build` (`tsc -b && vite build`, built in 5.35s)

## 11. Commands That Failed

- `docker --version`, `nvidia-smi`, `psql`, `ollama` — not installed / not on `PATH`.
- Running `pytest` inside restricted sandbox hangs in Python `asyncio` `socket._fallback_socketpair`; running with `BypassSandbox: true` passes cleanly.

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
3. Open `http://127.0.0.1:5173`.

## 13. Database Configuration

- Active local dev: `sqlite+aiosqlite:///E:/Surgical-AI/storage/surgical_ai.db`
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

- See `docs/KNOWN_ISSUES.md`.

## 18. Outstanding Tasks

- Milestone 3 through Milestone 7 (see `docs/TASKS.md`).

## 19. Next Recommended Action

Begin **Milestone 3 — Surgical Phase Recognition**:
1. Inspect CAMMA `Surgical-Phase-Recognition` and `SurgFormer` repositories (README, requirements, licenses, weights availability, Windows/CPU compatibility) and record findings in `docs/RESEARCH_REFERENCES.md` and `docs/DATASETS.md`.
2. Design and implement the model-independent phase recognition adapter interface in `backend/app/phase_recognition/` (returning honest `unavailable` / `unconfigured` status when no validated checkpoint is present, plus full support for running compatible exported checkpoints when supplied).
3. Wire `POST /api/v1/videos/{id}/analyze-phases` and phase timeline visualization in `frontend/src/timeline/`.

## 20. Current Git Branch and Latest Commit

- Branch: `master`
- Latest commits:
  - `27e836f` — `feat(milestone-2): add FFmpeg video processing, frame extraction, and event timeline`
  - `ba6b040` — `feat(milestone-1): initialize Surgical AI foundation, video upload, and playback`

## 21. Important Research References

- See `docs/RESEARCH_REFERENCES.md`.

## 22. Security and Licensing Concerns

- `.env`, `*.db`, `storage/videos/*`, and `node_modules/` are gitignored.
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
