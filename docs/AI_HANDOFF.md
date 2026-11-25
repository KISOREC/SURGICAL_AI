# AI Handoff — Persistent Project Memory

> **RULE:** Every AI coding agent MUST read this file before modifying code, and MUST update it after every meaningful task or before context ends.

## 1. Project Objective

Build **Surgical AI v0.1**, a local-first, open-source, CPU-compatible AI-powered surgical education and video understanding platform for MBBS students, medical educators, and simulation trainees. It transforms recorded surgical procedures and simulation videos into structured, narrated, visually annotated, evidence-grounded lessons. Strictly educational; never clinical navigation.

## 2. Current Development Stage

- **Active Milestone:** Milestone 5.1 — Final Reliability, Evidence Validation & Educational Quality Audit (**COMPLETED**)
- **Next Milestone:** Milestone 6 — Live Simulation

## 3. Completed Features

- **Milestone 1 — Foundation:** Modular repo structure, Git, FastAPI backend (`health`, video upload/list/metadata/delete, HTTP `206` Range streaming), React + Vite + Tailwind frontend + HTML5 player.
- **Milestone 2 — Video Intelligence Foundation:** Portable FFmpeg/FFprobe `9.1-essentials_build` (`E:\tools\ffmpeg\`), probing, thumbnails, timestamped frame extraction (`pts_time`), `ExtractedFrame` & `SurgicalEvent` storage, `SurgicalTimeline` UI.
- **Milestone 3 — Surgical Phase Recognition:** Upstream repo/dataset audit, CPU PyTorch `2.15.0+cpu`, `MobileNetV3-Small + MS-TCN` baseline + `PhaseRecognitionAdapter` (`checkpoint_required` guard), verified phase import, `PhaseAnalysisPanel` UI.
- **Milestone 4 — AI Surgical Instructor:** `KnowledgeChunk` (`pgvector` + SQLite JSON), cited medical chunks, RAG search/ingestion/review, Ollama/template LLM adapter, structured lesson builder, offline Windows SAPI5 TTS (`pyttsx3`), optional `faster-whisper` audio transcription, timestamped Q&A, self-check MCQs.
- **Milestone 5 — Intelligent Highlighting:** `VideoAnnotation` normalized `[0..1]` engine, independent SVG/Canvas overlay renderer, live `<canvas>` zoom magnifier, spotlight dimming, non-spatial uncertainty callouts, click-to-annotate studio.
- **Milestone 5.1 — Reliability & Evidence Audit:**
  - Verified all 60 extracted frame JPEGs load (`200 OK`) with `onError` image fallbacks in `SurgicalTimeline` and `LibraryPage`.
  - Replaced `"Visually Observed"` Q&A label with 4 distinct evidence categories (`frame_extracted`, `frame_inspected`, `ai_predictions`, `educator_verified`) plus relevance-gated out-of-scope refusal.
  - Separated `curriculum_guided` (non-timestamped 7 stages) from `video_grounded` segments (`teaching_mode`, `is_video_timestamped`).
  - Clarified Hepatocystic vs. Calot's original triangle anatomy in `seed_data.py`, added `safety-evidence-vs-curriculum`, expanded quiz to 7 MCQs with live scoring + `localStorage` persistence, updated stale `"Milestone 2"` event message, and verified end-to-end in live API & browser tests.

## 4. Incomplete Features

- **Milestone 6:** Experimental live webcam/simulator capture (`2–5 FPS` decoupled sampling, optional OpenCV ArUco marker tracking, honest instrument-model adapter, simulation session storage).
- **Milestone 7:** End-to-end testing, timestamp accuracy validation, offline verification, educator review workflow, v0.1 release.

## 5. Exact Files Created

- Milestones 1–5 + UX Fix: See `docs/CHANGELOG.md`.

## 6. Exact Files Modified

- Milestone 5.1: `backend/app/api/v1/videos.py`, `backend/app/database/session.py`, `backend/app/models/narration.py`, `backend/app/schemas/instructor.py`, `backend/app/services/{processing_service.py,instructor_service.py}`, `backend/app/annotations/service.py`, `backend/app/medical_knowledge/{seed_data.py,retriever.py}`, `backend/app/assessments/quiz_service.py`, `backend/tests/test_api.py`, `frontend/src/types/video.ts`, `frontend/src/pages/{LibraryPage.tsx,LessonWorkspacePage.tsx}`, `frontend/src/timeline/SurgicalTimeline.tsx`, `frontend/src/narration/NarrationPlayerPanel.tsx`, `frontend/src/ai-tutor/StudentQAPanel.tsx`, `frontend/src/assessments/SelfCheckQuizPanel.tsx`, `frontend/src/annotation-engine/AnnotationStudioPanel.tsx`, `README.md`, `docs/*`.

## 7. Architecture Decisions

- **Evidence & Curriculum Separation (`DEC-008`):** `curriculum_guided` segments never invent video timestamps (`is_video_timestamped=False`), and Q&A reports `frame_extracted`, `frame_inspected`, `ai_predictions`, and `educator_verified` separately so frame sampling is never confused with visual inspection.
- **Strict visual grounding:** Spatial overlays require `[0..1]` coordinates from `cv_detection`, `segmentation`, or `verified_annotation`; uncertain/unlocalized stages emit non-spatial `callout` cards.

## 8. Installed Dependencies

- Backend venv: `E:\Surgical-AI\backend\.venv`
- Frontend packages: `E:\Surgical-AI\frontend\node_modules`
- External binary: `E:\tools\ffmpeg\ffmpeg.exe` & `ffprobe.exe`

## 9. Dependency Versions

See [docs/DEPENDENCIES.md](DEPENDENCIES.md).

## 10. Commands That Successfully Worked

- `E:\Surgical-AI\backend\.venv\Scripts\python.exe -m pytest E:\Surgical-AI\backend\tests -v` (`8 passed in 23.86s`, run with `BypassSandbox: true`)
- `npm --prefix E:\Surgical-AI\frontend run build` (`tsc -b && vite build`, built in 5.69s)
- Live integration audit against Vite + FastAPI (`8d0d2a9f-164c-4260-a193-4c8ae90301a4` 2:38 video + 4s synthetic MP4) and browser subagent verification (`http://127.0.0.1:5173/lessons/8d0d2a9f-164c-4260-a193-4c8ae90301a4`).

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
- **Embeddings / LLM / TTS / Audio:** Local hashed semantic embedder + Ollama optional + `GroundedTemplateAdapter` + offline Windows SAPI5 TTS + `faster-whisper` (`tiny`, CPU `int8`) active.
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
1. Build `backend/app/surgical_vision/` with an OpenCV ArUco marker detector (`cv2.aruco`), replaceable instrument detection adapter (`checkpoint_required` guard when no weights exist in `models/instruments/`), and live simulation session persistence (`SimulationSession` + `SurgicalEvent` timeline).
2. Add `/api/v1/simulation/sessions*` endpoints to start/stop simulation sessions, analyze sampled frames (`2–5 FPS` rate without blocking video display), and list session history.
3. Build `frontend/src/pages/LiveSimulationPage.tsx` with `getUserMedia` live webcam/simulator display decoupled from async frame sampling, ArUco/instrument overlays, session timeline, and explicit experimental/non-competency notices.

## 20. Current Git Branch and Latest Commit

- Branch: `master`
- Latest commits:
  - Milestone 5.1 commit pending right after this doc update
  - `2787a9d` — `fix(ux): fix storage path, auto-process uploads, add Whisper grounding & 7-stage curriculum narration`
  - `5ae11a5` — `feat(milestone-5): add normalized visual annotation engine, zoom panel, and spotlight overlays`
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
