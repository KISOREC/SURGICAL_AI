# AI Handoff — Persistent Project Memory

> **RULE:** Every AI coding agent MUST read this file before modifying code, and MUST update it after every meaningful task or before context ends.

## 1. Project Objective

Build **Surgical AI v0.1**, a local-first, open-source, CPU-compatible AI-powered surgical education and video understanding platform for MBBS students, medical educators, and simulation trainees. It transforms recorded surgical procedures and simulation videos into structured, narrated, visually annotated, evidence-grounded lessons. Strictly educational; never clinical navigation.

## 2. Current Development Stage

- **Active Milestone:** Milestone 5 — Intelligent Highlighting (**COMPLETED**)
- **Next Milestone:** Milestone 6 — Live Simulation

## 3. Completed Features

- **Milestone 1 — Foundation:** Modular repo structure, Git, FastAPI backend (`health`, video upload/list/metadata/delete, HTTP `206` Range streaming), React + Vite + Tailwind frontend + HTML5 player.
- **Milestone 2 — Video Intelligence Foundation:** Portable FFmpeg/FFprobe `9.1-essentials_build` (`E:\tools\ffmpeg\`), probing, thumbnails, timestamped frame extraction (`pts_time`), `ExtractedFrame` & `SurgicalEvent` storage, `SurgicalTimeline` UI.
- **Milestone 3 — Surgical Phase Recognition:** Upstream repo/dataset audit, CPU PyTorch `2.15.0+cpu`, `MobileNetV3-Small + MS-TCN` baseline + `PhaseRecognitionAdapter` (`checkpoint_required` guard), verified phase import, `PhaseAnalysisPanel` UI.
- **Milestone 4 — AI Surgical Instructor:** `KnowledgeChunk` (`pgvector` + SQLite JSON), 13 seeded cited chunks, semantic RAG search/ingestion/review, Ollama/template LLM adapter, 4-stage lesson builder, offline Windows SAPI5 TTS (`pyttsx3`), timestamped Q&A, self-check MCQs.
- **Milestone 5 — Intelligent Highlighting:**
  - `VideoAnnotation` model & `/api/v1/videos/{id}/annotations*` endpoints enforcing `[0..1]` coordinates and verified/CV origins (never LLM-invented boxes).
  - Independent SVG/Canvas overlay renderer (`AnnotationOverlayRenderer.tsx`, `ZoomMagnifierPanel.tsx`, `AnnotationStudioPanel.tsx`) supporting arrows, boxes, polygon outlines, labels, spotlight dimming mask, live `<canvas>` zoom crop, non-spatial uncertainty callouts, and interactive click/drag coordinate authoring.

## 4. Incomplete Features

- **Milestone 6:** Experimental live webcam/simulator capture (`2–5 FPS` decoupled sampling, optional OpenCV ArUco marker tracking, honest instrument-model adapter, simulation session storage).
- **Milestone 7:** End-to-end testing, timestamp accuracy validation, offline verification, educator review workflow, v0.1 release.

## 5. Exact Files Created

- Milestones 1–4: See `docs/CHANGELOG.md`.
- Milestone 5: `backend/app/models/annotation.py`, `backend/app/schemas/annotation.py`, `backend/app/annotations/service.py`, `backend/app/api/v1/annotations.py`, `frontend/src/annotation-engine/{AnnotationOverlayRenderer.tsx,ZoomMagnifierPanel.tsx,AnnotationStudioPanel.tsx}`.
- Post-M5 UX upgrade: `backend/app/narration/transcriber.py` (`faster-whisper==1.2.1`), auto-FFmpeg processing on upload, `STORAGE_ROOT=storage` path guard, full 7-stage curriculum-guided narration fallback, `<video poster>`, and continuous narration playback.

## 6. Exact Files Modified

- Milestone 5: `backend/app/models/video.py`, `backend/app/database/session.py`, `backend/app/api/v1/router.py`, `backend/tests/test_api.py`, `frontend/src/types/video.ts`, `frontend/src/lib/api.ts`, `frontend/src/video-player/SurgicalVideoPlayer.tsx`, `frontend/src/pages/LessonWorkspacePage.tsx`, `docs/*`.

## 7. Architecture Decisions

- **Strict visual grounding:** All spatial overlays require normalized `[0..1]` coordinates from `cv_detection`, `segmentation`, or `verified_annotation`; uncertain/unlocalized stages emit non-spatial `callout` cards (`educator_callout`).
- **Live video magnifier:** `ZoomMagnifierPanel` draws directly from the active `<video>` element onto a `<canvas>` using normalized crop coordinates, staying decoupled from backend CV models.

## 8. Installed Dependencies

- Backend venv: `E:\Surgical-AI\backend\.venv`
- Frontend packages: `E:\Surgical-AI\frontend\node_modules`
- External binary: `E:\tools\ffmpeg\ffmpeg.exe` & `ffprobe.exe`

## 9. Dependency Versions

See [docs/DEPENDENCIES.md](DEPENDENCIES.md).

## 10. Commands That Successfully Worked

- `E:\Surgical-AI\backend\.venv\Scripts\python.exe -m pytest E:\Surgical-AI\backend\tests -v` (`7 passed in 20.66s`, run with `BypassSandbox: true`)
- `npm --prefix E:\Surgical-AI\frontend run build` (`tsc -b && vite build`, built in 6.38s)

## 11. Commands That Failed

- `docker --version`, `nvidia-smi`, `psql`, `ollama` — not installed / not on `PATH`.
- Running `pytest` inside restricted sandbox hangs in Python `asyncio` `socket._fallback_socketpair`; running with `BypassSandbox: true` passes cleanly.

## 12. Current Application Startup Procedure

1. Backend: `cd E:\Surgical-AI\backend && .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000`
2. Frontend: `cd E:\Surgical-AI\frontend && npm run dev`
3. Open `http://127.0.0.1:5173`.

## 13. Database Configuration

- Active local dev: `sqlite+aiosqlite:///E:/Surgical-AI/storage/surgical_ai.db`
- Future Postgres + pgvector target: `docker-compose.yml` (`pgvector/pgvector:pg16`).

## 14. Model Installation Status

- **Phase recognition:** Adapter ready (`mstcn_mobilenetv3_cpu`); awaiting exported Cholec80 `.pt` checkpoint in `models/phase/`.
- **Embeddings / LLM / TTS:** Local hashed semantic embedder + Ollama optional + `GroundedTemplateAdapter` + offline Windows SAPI5 TTS active.
- **Instrument detection:** Pending (Milestone 6).

## 15. Dataset Access Status

- `Cholec80`, `CholecT50`, `TMVP-SurVideo`, `EgoSurgery` documented in `docs/DATASETS.md`; none downloaded locally.

## 16. Model Checkpoints and Locations

- Phase checkpoint path: `E:\Surgical-AI\models\phase\` (currently empty).

## 17. Known Bugs

- See `docs/KNOWN_ISSUES.md`.

## 18. Outstanding Tasks

- Milestone 6 and Milestone 7 (see `docs/TASKS.md`).

## 19. Next Recommended Action

Begin **Milestone 6 — Live Simulation**:
1. Build `backend/app/surgical_vision/` with an OpenCV ArUco marker detector (clean original implementation using `cv2.aruco`), optional instrument detection adapter interface (reporting `checkpoint_required` honestly if no YOLO weights are placed in `models/instruments/`), and live simulation session persistence (`SimulationSession` / `SurgicalEvent` timeline).
2. Add `/api/v1/simulation/sessions*` endpoints to start/stop simulation sessions, analyze sampled frames (`2–5 FPS` rate without blocking video display), and list session history.
3. Build `frontend/src/pages/LiveSimulationPage.tsx` with `getUserMedia` live webcam/simulator display decoupled from async frame sampling + prediction/ArUco overlay + session timeline + clear experimental/non-clinical disclaimer.

## 20. Current Git Branch and Latest Commit

- Branch: `master`
- Latest commits:
  - Milestone 5 commit pending right after this doc update
  - `c8b44dd` — `feat(milestone-4): add medical knowledge RAG, AI surgical instructor, offline TTS, and Q&A UI`
  - `93f705b` — `feat(milestone-3): add CPU MS-TCN phase adapter, repo audit, and phase timeline UI`
  - `fecf49a` — `docs: record Milestone 2 commit hash in AI_HANDOFF.md`
  - `27e836f` — `feat(milestone-2): add FFmpeg video processing, frame extraction, and event timeline`
  - `ba6b040` — `feat(milestone-1): initialize Surgical AI foundation, video upload, and playback`

## 21. Important Research References

- See `docs/RESEARCH_REFERENCES.md`.

## 22. Security and Licensing Concerns

- Respect `CC BY-NC-SA 4.0` on CAMMA repositories and Cholec80/CholecT50; review Ultralytics AGPL-3.0 before integrating YOLO weights.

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
