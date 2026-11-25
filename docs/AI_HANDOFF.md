# AI Handoff — Persistent Project Memory

> **RULE:** Every AI coding agent MUST read this file before modifying code, and MUST update it after every meaningful task or before context ends.

## 1. Project Objective

Build **Surgical AI v0.1**, a local-first, open-source, CPU-compatible AI-powered surgical education and video understanding platform for MBBS students, medical educators, and simulation trainees. It transforms recorded surgical procedures and simulation videos into structured, narrated, visually annotated, evidence-grounded lessons. Strictly educational; never clinical navigation.

## 2. Current Development Stage

- **Active Milestone:** Milestone 4 — AI Surgical Instructor (**COMPLETED**)
- **Next Milestone:** Milestone 5 — Intelligent Highlighting

## 3. Completed Features

- **Milestone 1 — Foundation:** Modular repo structure, Git, FastAPI backend (`health`, video upload/list/metadata/delete, HTTP `206` Range streaming), React + Vite + Tailwind frontend + HTML5 player.
- **Milestone 2 — Video Intelligence Foundation:** Portable FFmpeg/FFprobe `9.1-essentials_build` (`E:\tools\ffmpeg\`), video probing, thumbnails, timestamped frame extraction (`pts_time`), `ExtractedFrame` & `SurgicalEvent` ORM storage, and `SurgicalTimeline` UI.
- **Milestone 3 — Surgical Phase Recognition:** Upstream repo/dataset audit, CPU PyTorch `2.15.0+cpu`, `MobileNetV3-Small + MS-TCN` baseline + `PhaseRecognitionAdapter` (`checkpoint_required` guard when weights absent), verified phase import, and `PhaseAnalysisPanel` UI.
- **Milestone 4 — AI Surgical Instructor:**
  - Cited Medical Knowledge Engine (`KnowledgeChunk` with `pgvector` + SQLite JSON fallback, `LocalHashedSemanticEmbedder`, 13 seeded open-educational chunks, `/api/v1/knowledge*` search/ingestion/educator review).
  - Pluggable LLM adapter (`OllamaLLMAdapter` optional + `GroundedTemplateAdapter` offline fallback).
  - Structured lesson generator (`before_video`, `during_video`, `after_phase`, `end_summary`), offline Windows SAPI5 WAV narration (`WindowsSAPITTSAdapter` via `pyttsx3`), timestamped Q&A enforcing observed/predicted/knowledge/uncertain separation, and self-check MCQs.
  - Frontend `NarrationPlayerPanel`, `StudentQAPanel`, and `SelfCheckQuizPanel`.

## 4. Incomplete Features

- **Milestone 5:** Normalized-coordinate visual annotation engine (arrows, labels, boxes, outlines, zoomed-in explanatory panels, uncertainty fallback callouts) synchronized with playback & narration.
- **Milestone 6:** Experimental live webcam/simulator capture + optional ArUco tracking.
- **Milestone 7:** End-to-end validation, offline checks, educator review workflow, v0.1 release.

## 5. Exact Files Created

- Milestones 1–3: See `docs/CHANGELOG.md`.
- Milestone 4:
  - `backend/app/models/knowledge.py`, `backend/app/models/narration.py`
  - `backend/app/medical_knowledge/embeddings.py`, `seed_data.py`, `retriever.py`
  - `backend/app/narration/tts_engine.py`, `backend/app/services/llm_adapter.py`, `backend/app/assessments/quiz_service.py`
  - `backend/app/schemas/instructor.py`, `backend/app/services/instructor_service.py`
  - `backend/app/api/v1/knowledge.py`, `backend/app/api/v1/instructor.py`
  - `frontend/src/narration/NarrationPlayerPanel.tsx`, `frontend/src/ai-tutor/StudentQAPanel.tsx`, `frontend/src/assessments/SelfCheckQuizPanel.tsx`

## 6. Exact Files Modified

- Milestone 4: `backend/requirements.txt`, `backend/app/core/config.py`, `backend/app/database/session.py`, `backend/app/models/video.py`, `backend/app/services/video_service.py`, `backend/app/api/v1/router.py`, `backend/tests/test_api.py`, `frontend/src/types/video.ts`, `frontend/src/lib/api.ts`, `frontend/src/pages/LessonWorkspacePage.tsx`, `docs/*`.

## 7. Architecture Decisions

- **Dual vector store (`DEC-007`):** `KnowledgeChunk.embedding` uses `Vector(384).with_variant(JSON(), "sqlite")`, enabling immediate zero-Docker offline execution and seamless PostgreSQL `pgvector` switchover.
- **Epistemic separation:** Instructor Q&A separates `visually_observed`, `ai_predictions`, `established_medical_knowledge`, and `uncertain_or_unverified`.
- **Thread-safe offline TTS:** `WindowsSAPITTSAdapter` serializes SAPI5 calls with explicit `pythoncom.CoInitialize()` inside `asyncio.to_thread`.

## 8. Installed Dependencies

- Backend venv: `E:\Surgical-AI\backend\.venv`
- Frontend packages: `E:\Surgical-AI\frontend\node_modules`
- External binary: `E:\tools\ffmpeg\ffmpeg.exe` & `ffprobe.exe`

## 9. Dependency Versions

See [docs/DEPENDENCIES.md](DEPENDENCIES.md) (Milestone 4 additions: `pyttsx3==2.99`, `comtypes==1.5.0`, `pypiwin32==223`, `pywin32==312`).

## 10. Commands That Successfully Worked

- `E:\Surgical-AI\backend\.venv\Scripts\python.exe -m pip install --no-cache-dir pyttsx3`
- `E:\Surgical-AI\backend\.venv\Scripts\python.exe -m pytest E:\Surgical-AI\backend\tests -v` (`6 passed in 28.51s`, run with `BypassSandbox: true`)
- `npm --prefix E:\Surgical-AI\frontend run build` (`tsc -b && vite build`, built in 6.88s)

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
- **Embeddings:** Local deterministic 384-D `LocalHashedSemanticEmbedder` active offline.
- **LLM:** Optional `OllamaLLMAdapter` (`qwen2.5:3b-instruct`); offline `GroundedTemplateAdapter` active when Ollama is not running.
- **TTS:** Offline Windows SAPI5 (`pyttsx3_sapi5`) active and verified.
- **Instrument detection:** Pending (Milestone 5/6).

## 15. Dataset Access Status

- `Cholec80`, `CholecT50`, `TMVP-SurVideo`, `EgoSurgery` documented in `docs/DATASETS.md`; none downloaded locally.

## 16. Model Checkpoints and Locations

- Phase checkpoint path: `E:\Surgical-AI\models\phase\` (currently empty).

## 17. Known Bugs

- See `docs/KNOWN_ISSUES.md`.

## 18. Outstanding Tasks

- Milestone 5 through Milestone 7 (see `docs/TASKS.md`).

## 19. Next Recommended Action

Begin **Milestone 5 — Intelligent Highlighting**:
1. Create `backend/app/annotations/` ORM/schemas/service/API supporting normalized `[0..1]` coordinate overlays (`arrow`, `label`, `box`, `outline`, `zoom_panel`, `callout`) with mandatory `timestamp`, `duration`, `source` (`cv_detection` | `segmentation` | `verified_annotation` | `educator_callout`), and `confidence` — never LLM-invented coordinates.
2. Build `frontend/src/annotation-engine/AnnotationOverlayRenderer.tsx` (SVG/Canvas overlay over `SurgicalVideoPlayer`, optional dimming outside target region, zoomed-in crop panel, animated transitions, and uncertainty text callout fallback).
3. Synchronize visual annotations with playback timestamps and narration segments.

## 20. Current Git Branch and Latest Commit

- Branch: `master`
- Latest commits:
  - Milestone 4 commit pending right after this doc update
  - `93f705b` — `feat(milestone-3): add CPU MS-TCN phase adapter, repo audit, and phase timeline UI`
  - `fecf49a` — `docs: record Milestone 2 commit hash in AI_HANDOFF.md`
  - `27e836f` — `feat(milestone-2): add FFmpeg video processing, frame extraction, and event timeline`
  - `ba6b040` — `feat(milestone-1): initialize Surgical AI foundation, video upload, and playback`

## 21. Important Research References

- See `docs/RESEARCH_REFERENCES.md`.

## 22. Security and Licensing Concerns

- Respect `CC BY-NC-SA 4.0` on CAMMA repositories and Cholec80/CholecT50; do not ingest copyrighted textbooks without permission.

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
