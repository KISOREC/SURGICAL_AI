# AI Handoff — Persistent Project Memory

> **RULE:** Every AI coding agent MUST read this file before modifying code, and MUST update it after every meaningful task or before context ends.

## 1. Project Objective

Build **Surgical AI v0.1**, a local-first, open-source, CPU-compatible AI-powered surgical education and video understanding platform for MBBS students, medical educators, and simulation trainees. It transforms recorded surgical procedures and simulation videos into structured, narrated, visually annotated, evidence-grounded lessons. Strictly educational; never clinical navigation.

## 2. Current Development Stage

- **Active Milestone:** **Judge Demo Edition v0.1 (Production UI Transformation + Authorized Judge Demonstration Profile)** (**Implemented & backend/build verified**; awaiting Chrome DevTools remote debugging connection for live screenshots/walkthrough and owner review before **Stage 7.3 — Educator Review Workflow**)
- **Next Milestone:** Complete interactive Chromium UI walkthrough & screenshots -> Owner review/push -> Stage 7.3 (Educator Review Workflow) -> Stages 7.4–7.5 -> Final `v0.1` checklist

## 3. Completed Features

- **Milestones 1–7.1:** Core video ingestion, FFmpeg extraction, CPU MS-TCN phase adapter (`checkpoint_required`), RAG instructor + offline TTS + 7-MCQ quiz, normalized visual overlays, experimental live webcam simulation + 2D ArUco, synchronized live WAV narration + Post-Session Learning Mode replay + combined MP4 export, and 13-step E2E integration verification (`b649f56`).
- **Public Product Release v0.1 (Trial & Activation Foundation):**
  - Server-side 10-hour (`36,000s`) cumulative trial (`NOT_STARTED`, `ACTIVE`, `PAUSED`, `EXPIRED`, `ACTIVATED`) stored in `licensing_authority.db` with visible 30s heartbeats, `sendBeacon` pause-on-unload, implausible heartbeat rejection, and `15-minute` offline continuity limit.
  - Asymmetric Ed25519 signed entitlement tokens + HMAC-SHA256 hashed activation keys (`LICENSE_KEY_PEPPER`) + `/activate` sliding-window rate limiter (`5/60s`) + device slots/transfer deactivation + authenticated admin HTTP routes & CLI (`scripts/license_admin.py`).
  - Centralized `require_feature(...)` policy separating Public, 10h Trial, and Activated features without deleting user videos/notes/captions upon expiration, paired with `/license` screen, header status pill, and non-blocking Trial banner.
  - Public GitHub release docs (`README.md`, screenshots in `docs/screenshots/`, `PROPOSED_LICENSE_DRAFT.md`, `SECURITY.md`, `CONTRIBUTING.md`, `docs/LICENSING.md`, `docs/TRIAL_ACCESS.md`).

## 4. Incomplete Features

- **Milestone 7 (Remaining Substages):** Stage 7.3 (Educator Review Workflow), Stage 7.4 (Educational Quality Audit), Stage 7.5 (`v0.1` Release Preparation). Interactive Chrome DevTools UI pass for Stage 7.2 hardening was not re-run cleanly (`DevToolsActivePort` absent because Chrome remote debugging was off).

## 5. Exact Files Created

- Judge Demo Edition v0.1: `backend/app/api/v1/dashboard.py`, `frontend/src/stores/useDemoStore.ts`, `frontend/src/components/GuidedDemoDrawer.tsx`, `frontend/src/pages/{OverviewPage.tsx,SessionReplayPage.tsx,AssessmentsPage.tsx,EducatorWorkspacePage.tsx,CapabilitiesRoadmapPage.tsx}`.
- Stage 7.2: `backend/tests/test_reliability_7_2.py`.
- Stage 7.1: *None*.
- Milestone 6.2: `frontend/src/simulation/SyncedSimulationTrackPanel.tsx`.
- Milestone 6: `backend/app/models/simulation.py`, `backend/app/schemas/simulation.py`, `backend/app/surgical_vision/{instrument_adapter.py,aruco_tracker.py}`, `backend/app/services/simulation_service.py`, `backend/app/api/v1/simulation.py`, `frontend/src/types/simulation.ts`, `frontend/src/simulation/SimulationInstructorPanel.tsx`, `frontend/src/pages/LiveSimulationPage.tsx`, `docs/SIMULATION_ARUCO_GUIDE.md`. (Earlier milestones: See `docs/CHANGELOG.md`.)

## 6. Exact Files Modified

- Judge Demo Edition v0.1: `.env.example`, `README.md`, `backend/app/core/config.py`, `backend/app/schemas/licensing.py`, `backend/app/licensing/policy.py`, `backend/app/services/licensing_service.py`, `backend/app/api/v1/router.py`, `backend/tests/test_licensing.py`, `frontend/src/{App.tsx,index.css,lib/api.ts,types/licensing.ts,components/Layout.tsx,pages/LibraryPage.tsx,pages/LessonWorkspacePage.tsx,pages/LiveSimulationPage.tsx,pages/LicenseAccessPage.tsx,timeline/PhaseAnalysisPanel.tsx,narration/NarrationPlayerPanel.tsx}`, `docs/{AI_HANDOFF.md,CHANGELOG.md,DECISIONS.md,KNOWN_ISSUES.md,TASKS.md}`.
- Stage 7.2: `backend/app/video_processing/ffmpeg_service.py`, `backend/app/services/{video_service.py,processing_service.py,simulation_service.py}`, `backend/app/main.py`, `frontend/src/pages/LiveSimulationPage.tsx`, `frontend/src/simulation/{SyncedSimulationTrackPanel.tsx,SimulationInstructorPanel.tsx}`, `frontend/src/narration/NarrationPlayerPanel.tsx`, `frontend/src/video-player/SurgicalVideoPlayer.tsx`, `docs/{AI_HANDOFF.md,CHANGELOG.md,DECISIONS.md,KNOWN_ISSUES.md,TASKS.md}`.
- Stage 7.1: `frontend/src/simulation/SyncedSimulationTrackPanel.tsx`, `frontend/src/narration/NarrationPlayerPanel.tsx`, `frontend/src/simulation/SimulationInstructorPanel.tsx`, `docs/{AI_HANDOFF.md,CHANGELOG.md,DECISIONS.md,KNOWN_ISSUES.md,TASKS.md}`.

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

- `E:\Surgical-AI\backend\.venv\Scripts\python.exe -m pytest backend/tests/test_api.py backend/tests/test_licensing.py backend/tests/test_reliability_7_2.py -v` (`19 passed in 65.79s`, run with `BypassSandbox: true`)
- `npm --prefix E:\Surgical-AI\frontend run build` (`tsc -b && vite build`, built in 6.90s; `dist/assets/index-Ce95rzRi.js`, `324.58 kB` entry + code-split page chunks)
- Live HTTP checks against `GET /api/v1/dashboard/summary` and `GET /api/v1/licensing/status` (`200 OK`)
- Stage 7.2 empirical synthetic video benchmarks (`4s 360p` and `65s 720p / 86.99 MB`): `tracemalloc` peak `184.83 MB`, frame extraction capped at `60` (`1041.9 ms`), combined MP4 export (`370.6 ms`), `GET /api/v1/health` (`44.47 ms`), `GET /api/v1/videos` (`19.83 ms`).
- `E:\Surgical-AI\backend\.venv\Scripts\python.exe E:\Surgical-AI\scripts\license_admin.py issue/revoke` (verified CLI issuance & revocation)
- Browser subagent acceptance audit across `/` (`NOT_STARTED`, `PAUSED`, `ACTIVATED`), `/license` (invalid key `404`, trial pause/resume reload persistence, valid key activation & deactivation), `/lessons/8d0d2a9f-164c-4260-a193-4c8ae90301a4`, and `/simulation` (`0` console/page errors).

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

Complete the interactive Chromium UI walkthrough & fresh Judge Demo UI screenshots (requires Chrome `chrome://inspect/#remote-debugging` enabled on host) and review changes before pushing to GitHub, then proceed sequentially to **Milestone 7, Stage 7.3 — Educator Review Workflow** upon approval.

## 20. Current Git Branch and Latest Commit

- Branch: `master` (published to remote `origin` `https://github.com/KISOREC/SURGICAL_AI`; local commits awaiting owner review before push)
- Latest commits:
  - Judge Demo Edition v0.1 (`Healthcare SaaS UI + Authorized Demo Profile`) pending commit right after this doc update
  - `e48196e` — `chore(milestone-7.2): harden FFmpeg timeouts, atomic staging, media cleanup, and reliability tests`
  - `05e9617` — `release(v0.1): add 10-hour trial, Ed25519 licensing, access UI, and GitHub release docs` (pre-7.2 tag `checkpoint-pre-7.2`)
  - `b649f56` — `chore(milestone-7.1): complete end-to-end integration audit and fix audio seek AbortError`
  - `ae8d0ad` — `feat(milestone-6.2): harden live simulation reliability and add synchronized audio/video replay`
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
