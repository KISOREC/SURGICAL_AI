# AI Handoff — Persistent Project Memory

> **RULE:** Every AI coding agent MUST read this file before modifying code, and MUST update it after every meaningful task or before context ends.

## 1. Project Objective

Build **Surgical AI v0.1**, a local-first, open-source, CPU-compatible AI-powered surgical education and video understanding platform for MBBS students, medical educators, and simulation trainees. It transforms recorded surgical procedures and simulation videos into structured, narrated, visually annotated, evidence-grounded lessons. Strictly educational; never clinical navigation.

## 2. Current Development Stage

- **Active Milestone:** Milestones 6.1 & 6.2 — Live Simulation Reliability & Synchronized Instructor Replay (**COMPLETED**)
- **Next Milestone:** Milestone 7 — Integration, Hardening & Educator Workflows

## 3. Completed Features

- **Milestone 1 — Foundation:** Modular repo structure, Git, FastAPI backend (`health`, video upload/list/metadata/delete, HTTP `206` Range streaming), React + Vite + Tailwind frontend + HTML5 player.
- **Milestone 2 — Video Intelligence Foundation:** Portable FFmpeg/FFprobe `9.1-essentials_build` (`E:\tools\ffmpeg\`), probing, thumbnails, timestamped frame extraction (`pts_time`), `ExtractedFrame` & `SurgicalEvent` storage, `SurgicalTimeline` UI.
- **Milestone 3 — Surgical Phase Recognition:** Upstream repo/dataset audit, CPU PyTorch `2.15.0+cpu`, `MobileNetV3-Small + MS-TCN` baseline + `PhaseRecognitionAdapter` (`checkpoint_required` guard), verified phase import, `PhaseAnalysisPanel` UI.
- **Milestone 4 — AI Surgical Instructor:** `KnowledgeChunk` (`pgvector` + SQLite JSON), cited medical chunks, RAG search/ingestion/review, Ollama/template LLM adapter, structured lesson builder, offline Windows SAPI5 TTS (`pyttsx3`), optional `faster-whisper` audio transcription, timestamped Q&A, self-check MCQs.
- **Milestone 5 — Intelligent Highlighting:** `VideoAnnotation` normalized `[0..1]` engine, independent SVG/Canvas overlay renderer, live `<canvas>` zoom magnifier, spotlight dimming, non-spatial uncertainty callouts, click-to-annotate studio.
- **Milestone 5.1 — Reliability & Evidence Audit:** 60/60 frame JPEGs verified, 4-part evidence categories (`frame_extracted`, `frame_inspected`, `ai_predictions`, `educator_verified`), non-timestamped 7-stage `curriculum_guided` separation, Anatomy & 7-MCQ Quiz audit (`a3fb5b9`).
- **Milestones 6, 6.1 & 6.2 — Live Simulation Environment & Synchronized Replay:**
  - Browser `MediaDevices` webcam interface with device switching, busy/denied error handling, and automatic track closure on `Stop & Finalize` / `beforeunload` / `pagehide`.
  - Persistent `SimulationSession`, `SimulationFrame` (`content_hash` dedup, bounded 360 frames), `SimulationEvent`, and `SimulationNarrationSegment` tables.
  - Decoupled low-FPS (1–3 FPS default, 5 FPS max) frame sampling (`inFlightRef` + `asyncio.Lock` `drop_when_busy_keep_latest`), clickable Frame Inspector, manifest validation (`Instrument Detection Unavailable`), experimental 2D ArUco (`DICT_4X4_50`), and Post-Session Educational Summary (`GET /sessions/{id}/summary`).
  - Synchronized Live Curriculum Instructor (`LIVE SIMULATION MODE`) with WAV synthesis (`tts_engine`), live captions, pause/resume lockstep with `MediaRecorder`, pause-on-ask, bookmarks, interrupted recording chunk recovery, and Post-Session Learning Mode (`POST-SESSION LEARNING MODE`, `SyncedSimulationTrackPanel`) with WebVTT captions and FFmpeg-muxed MP4 export preserving the original video byte-for-byte.

## 4. Incomplete Features

- **Milestone 7:** End-to-end testing, timestamp accuracy validation, offline verification, educator review workflow, v0.1 release.

## 5. Exact Files Created

- Milestone 6.2: `frontend/src/simulation/SyncedSimulationTrackPanel.tsx`.
- Milestone 6: `backend/app/models/simulation.py`, `backend/app/schemas/simulation.py`, `backend/app/surgical_vision/{instrument_adapter.py,aruco_tracker.py}`, `backend/app/services/simulation_service.py`, `backend/app/api/v1/simulation.py`, `frontend/src/types/simulation.ts`, `frontend/src/simulation/SimulationInstructorPanel.tsx`, `frontend/src/pages/LiveSimulationPage.tsx`, `docs/SIMULATION_ARUCO_GUIDE.md`. (Earlier milestones: See `docs/CHANGELOG.md`.)

## 6. Exact Files Modified

- Milestones 6.1 & 6.2: `backend/app/{models/simulation.py,database/session.py,schemas/simulation.py,surgical_vision/instrument_adapter.py,services/simulation_service.py,api/v1/simulation.py,api/v1/videos.py}`, `backend/tests/test_api.py`, `frontend/src/{types/simulation.ts,lib/api.ts,simulation/SimulationInstructorPanel.tsx,pages/LiveSimulationPage.tsx,video-player/SurgicalVideoPlayer.tsx,pages/LessonWorkspacePage.tsx}`, `README.md`, `docs/{AI_HANDOFF.md,ARCHITECTURE.md,CHANGELOG.md,DECISIONS.md,KNOWN_ISSUES.md,TASKS.md}`.

## 7. Architecture Decisions

- **Live Simulation Non-Blocking Capture (`DEC-009`) & Immutable Sync (`DEC-010`):** Camera capture and optional `MediaRecorder` stay local in the browser; frame sampling uses a non-blocking drop policy; original camera video (`storage/videos/{video_id}.mp4`), instructor WAV segments (`storage/narration/sim_{session_id}/`), and post-session standalone lessons (`NarrationSegment`) remain strictly separate, with optional FFmpeg combined export.
- **Evidence & Curriculum Separation (`DEC-008`):** `curriculum_guided` explanations never claim to observe live camera activity; Q&A and summaries report `Instrument Detection Unavailable` (`checkpoint_required`) and the 4 evidence categories separately.

## 8. Installed Dependencies

- Backend venv: `E:\Surgical-AI\backend\.venv`
- Frontend packages: `E:\Surgical-AI\frontend\node_modules`
- External binary: `E:\tools\ffmpeg\ffmpeg.exe` & `ffprobe.exe`

## 9. Dependency Versions

See [docs/DEPENDENCIES.md](DEPENDENCIES.md).

## 10. Commands That Successfully Worked

- `E:\Surgical-AI\backend\.venv\Scripts\python.exe -m pytest E:\Surgical-AI\backend\tests -v` (`11 passed in 37.37s`, run with `BypassSandbox: true`)
- `npm --prefix E:\Surgical-AI\frontend run build` (`tsc -b && vite build`, built in 8.01s; `dist/assets/index-DpZJG3IO.js`, `427.39 kB`)
- Live HTTP smoke script (`verify_live_m61_m62.py`) against `http://127.0.0.1:5173`: verified 7-stage curriculum, `Instrument Detection Unavailable`, SHA-256 duplicate prevention, `124.0s` frame timestamp, ArUco ID 7, live WAV synthesis (`RIFF`), post-session summary, `.webm` transcode handoff, SHA-256 original video invariance, FFmpeg combined MP4 export (`25415` bytes), and Milestone 5.1 regression.
- Browser subagent verification (`http://127.0.0.1:5173/simulation`, `/lessons/{video_id}`, and `/`): 2+ minute live capture (`02:14`, `88 saved / 8 dropped @ 1.5 FPS`), device switching, synchronized pause/resume, Stage 2 WAV narration (`00:20–02:14`), Q&A/notes/bookmarks, frame inspector, auto-closed camera tracks, reload persistence, Post-Session Learning Mode caption overlay & timeline seek, non-destructive `Generate Narrated Lesson` (`10 segments`), clean delete, and 0 console errors.

## 11. Commands That Failed

- `docker --version`, `nvidia-smi`, `psql`, `ollama` — not installed / not on `PATH`.
- Running `pytest` inside restricted sandbox hangs in Python `asyncio` `socket._fallback_socketpair`; running with `BypassSandbox: true` passes cleanly.

## 12. Current Application Startup Procedure

1. Backend: `cd E:\Surgical-AI\backend && .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000`
2. Frontend: `cd E:\Surgical-AI\frontend && npm run dev`
3. Open `http://127.0.0.1:5173` (Lesson Library) or `http://127.0.0.1:5173/simulation` (Live Simulation).

## 13. Database Configuration

- Active local dev: `sqlite+aiosqlite:///E:/Surgical-AI/storage/surgical_ai.db`
- Future Postgres + pgvector target: `docker-compose.yml` (`pgvector/pgvector:pg16`).

## 14. Model Installation Status

- **Phase recognition:** Adapter ready (`mstcn_mobilenetv3_cpu`); awaiting exported Cholec80 `.pt` checkpoint in `models/phase/`.
- **Embeddings / LLM / TTS / Audio:** Local hashed semantic embedder + Ollama optional + `GroundedTemplateAdapter` + offline Windows SAPI5 TTS + `faster-whisper` (`tiny`, CPU `int8`) active.
- **Instrument detection:** Adapter ready (`CheckpointInstrumentAdapter`); honestly reports `checkpoint_required` while `models/instruments/manifest.json` is absent.
- **ArUco simulation markers:** OpenCV `cv2.aruco` (`DICT_4X4_50`) active for experimental 2D normalized tracking (`calibrated_3d_pose=False`).

## 15. Dataset Access Status

- `Cholec80`, `CholecT50`, `TMVP-SurVideo`, `EgoSurgery` documented in `docs/DATASETS.md`; none downloaded locally.

## 16. Model Checkpoints and Locations

- Phase checkpoint path: `E:\Surgical-AI\models\phase\` (currently empty).
- Instrument checkpoint path: `E:\Surgical-AI\models\instruments\` (currently empty).

## 17. Known Bugs

- See `docs/KNOWN_ISSUES.md`.

## 18. Outstanding Tasks

- Milestone 7 (see `docs/TASKS.md`).

## 19. Next Recommended Action

Begin **Milestone 7 — Integration, Hardening & Educator Workflows**:
1. Run full end-to-end integration validation across Milestone 1–6 (upload, FFmpeg extraction, curriculum & video-grounded lessons, annotations, live simulation & recording handoff) plus timestamp accuracy verification.
2. Add educator review / verified annotation export & import workflow and confirm strict offline verification (zero unexpected outbound requests).
3. Finalize `v0.1` release documentation and smoke-test checklist.

## 20. Current Git Branch and Latest Commit

- Branch: `master`
- Latest commits:
  - Milestones 6.1 & 6.2 commit pending right after this doc update
  - `696969c` — `feat(milestone-6): add live simulation environment, decoupled frame pipeline, and 2D ArUco interface`
  - `a3fb5b9` — Milestone 5.1 reliability, evidence validation & educational quality audit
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
