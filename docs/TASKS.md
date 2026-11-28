# Tasks — Surgical AI v0.1

## Completed Tasks

- [x] Inspect host hardware, OS, Python, Node.js, Git, GPU, and disk space
- [x] Initialize Git repository and modular directory tree
- [x] Create mandatory documentation and AI handoff files
- [x] **Milestone 1 — Foundation:** FastAPI backend, video upload/list/metadata/delete, HTTP `206` Range streaming, React + Vite + Tailwind frontend + HTML5 player
- [x] **Milestone 2 — Video Intelligence Foundation:** Portable FFmpeg/FFprobe (`E:\tools\ffmpeg\`), probing, thumbnails, timestamped frame extraction (`pts_time`), `SurgicalEvent` storage, `SurgicalTimeline` UI
- [x] **Milestone 3 — Surgical Phase Recognition:** Upstream repo/dataset audit, CPU PyTorch `2.15.0+cpu`, `MobileNetV3-Small + MS-TCN` adapter (`checkpoint_required` guard), verified phase import, `PhaseAnalysisPanel` UI
- [x] **Milestone 4 — AI Surgical Instructor:** `KnowledgeChunk` (`pgvector` + SQLite JSON), cited medical knowledge base, RAG search/ingestion/review, Ollama/template LLM adapter, 4-stage lesson builder, offline Windows SAPI5 TTS (`pyttsx3`), timestamped Q&A, self-check MCQs
- [x] **Milestone 5 — Intelligent Highlighting:** `VideoAnnotation` normalized `[0..1]` engine, independent SVG/Canvas overlay renderer, live `<canvas>` zoom magnifier, spotlight dimming, non-spatial uncertainty callouts, click-to-annotate studio
- [x] **Milestone 5.1 — Reliability, Evidence Validation & Educational Quality Audit:**
  - [x] Diagnosed and resolved missing extracted frame thumbnails (re-indexed into `E:\Surgical-AI\storage\frames\`), added `Cache-Control: no-cache` on thumbnails, and added `onError` image fallbacks in `SurgicalTimeline` and `LibraryPage`
  - [x] Replaced `"Visually Observed"` Q&A label with explicit 4-part evidence separation (`frame_extracted`, `frame_inspected`, `ai_predictions`, `educator_verified`) plus out-of-scope uncertainty refusal
  - [x] Separated `curriculum_guided` (non-timestamped 7 stages) from `video_grounded` segments (eliminating fake evenly-spaced video timestamps)
  - [x] Audited 7-stage curriculum content & clarified Hepatocystic vs. Calot's original triangle anatomy in `seed_data.py` (with automatic seed refresh in `ensure_seed_knowledge`)
  - [x] Expanded assessments to 7 MCQs with live scoring and `localStorage` persistence across page reloads
  - [x] Replaced stale `"Milestone 2"` ingestion wording, added explicit event-count breakdown (`1 ingestion, 60 samples`), and verified audio/TTS failure retention
  - [x] Verified with `pytest` (`8 passed`), `vite build`, live integration script on 2:38 video + new synthetic clip, and real browser DOM verification

- [x] **Milestone 6, 6.1 & 6.2 — Live Simulation & Synchronized Instructor Replay:**
  - [x] Build experimental webcam / laparoscopic simulator capture page (`frontend/src/pages/LiveSimulationPage.tsx`) keeping display smooth and independent from inference pipeline, with `MediaDevices` permission/switching/cleanup (`Stop & Finalize` + page unload closes all tracks) and `MediaRecorder` pause/resume + interrupted recording recovery
  - [x] Implement low-rate frame sampling (1–3 FPS default, 5 FPS max) + duplicate-frame SHA-256 prevention + bounded 360-frame retention (`drop_when_busy_keep_latest`), clickable Frame Inspector, manifest validation (`Instrument Detection Unavailable`), experimental 2D ArUco tracking (`DICT_4X4_50`), and Post-Session Educational Summary (no competency score)
  - [x] Implement synchronized Live Simulation Instructor (`SimulationNarrationSegment` shared-clock WAV synthesis + WebVTT captions + pause-on-ask + bookmarks) and Post-Session Learning Mode synchronized video/audio/caption replay (`SyncedSimulationTrackPanel.tsx`), preserving the original camera video across standalone lesson regenerations plus optional combined MP4 export (`ffmpeg` `adelay` + `amix` + `mov_text`)

## Pending Tasks (Milestone 7)

- [ ] **Milestone 7 — Integration, Hardening & Educator Workflows:**
  - [x] **Stage 7.1 — End-to-End Integration:** Verified all 13 workflow steps end-to-end across HTTP/FFmpeg (`verify_stage_7_1.py`) and headless Chromium (`stage71_sample.mp4` upload -> Live Sim -> Synchronized Post-Session Replay -> Combined MP4 export), fixed `AbortError` & paused individual-segment replay sync in `SyncedSimulationTrackPanel.tsx`, `NarrationPlayerPanel.tsx`, and `SimulationInstructorPanel.tsx`, and re-verified cleanly.
  - [x] **Public Product Release v0.1 (GitHub Publication + 10-Hour Trial + License Activation):** Implemented server-side Ed25519 licensing authority, 10h (`36,000s`) cumulative trial, HMAC-SHA256 activation keys, rate limiting, central access control UI (`/license` + header pill + `FeatureGateNotice`), admin CLI (`scripts/license_admin.py`), source-available license draft (`PROPOSED_LICENSE_DRAFT.md`), `SECURITY.md`, `CONTRIBUTING.md`, `docs/LICENSING.md`, `docs/TRIAL_ACCESS.md`, and README screenshots.
  - [x] **Stage 7.2 — Reliability and Performance:** Hardened FFmpeg/FFprobe/transcode/export subprocess timeouts (`60s`/`180s`/`300s`) and partial-artifact cleanup, added `.tmp` atomic staging for video uploads/transcodes/combined MP4 exports and export removal on session delete, disposed async SQLAlchemy engines on shutdown, released `<video>`/`<audio>`/`<canvas>`/`MediaRecorder` chunk buffers on unmount and added missing-audio error recovery across frontend players, added automated reliability suite (`backend/tests/test_reliability_7_2.py`), and recorded empirical synthetic video benchmarks.
  - [x] **Judge Demo Edition v0.1 (UI Transformation + Authorized Demo Profile):** Redesigned dark surgical healthcare UI shell (9-item collapsible sidebar, top search, Guided Demo Drawer, database-backed Overview dashboard, Library filters, tabbed AI Learning Workspace, dedicated Session Replay, Assessments, Educator Workspace, Capabilities & Roadmap, and Settings/Access pages), cleaned/consolidated diagnostic warnings, and added owner-controlled environment Judge Demo authorization (`JUDGE_DEMO_ENABLED`) preserving normal trial/license behavior. (Interactive Chromium walkthrough pending Chrome remote debugging activation on host.)
  - [ ] **Stage 7.3 — Educator Review Workflow**
  - [ ] **Stage 7.4 — Educational Quality Audit**
  - [ ] **Stage 7.5 — v0.1 Release Preparation**

## Blocked Tasks

- *None*

## Future Improvements (Post-v0.1)

- Three.js / React Three Fiber interactive 3D anatomy viewer
- Learning analytics dashboard with Recharts
- Train Cholec80 MS-TCN / CholecT50 instrument models on Colab/Kaggle GPU
