# Changelog — Surgical AI

All meaningful code, dependency, and documentation modifications are recorded here.

---

## [0.1.0-judge-demo] — Judge Demo Edition v0.1 (Healthcare SaaS UI + Authorized Demo Profile)

Date: 2026-11-28
Version: 0.1.0
Feature: Production-Grade Healthcare UI Transformation, Lazy-Loaded 9-Route Shell, Database-Backed Overview, Guided Demo Mode, Capabilities Roadmap & Server-Controlled Judge Demo Profile
Files created:
- `backend/app/api/v1/dashboard.py`
- `frontend/src/stores/useDemoStore.ts`, `frontend/src/components/GuidedDemoDrawer.tsx`
- `frontend/src/pages/{OverviewPage.tsx,SessionReplayPage.tsx,AssessmentsPage.tsx,EducatorWorkspacePage.tsx,CapabilitiesRoadmapPage.tsx}`
Files modified:
- `.env.example`, `README.md`
- `backend/app/core/config.py`, `backend/app/schemas/licensing.py`, `backend/app/licensing/policy.py`, `backend/app/services/licensing_service.py`, `backend/app/api/v1/router.py`, `backend/tests/test_licensing.py`
- `frontend/src/{App.tsx,index.css,lib/api.ts,types/licensing.ts,components/Layout.tsx,pages/LibraryPage.tsx,pages/LessonWorkspacePage.tsx,pages/LiveSimulationPage.tsx,pages/LicenseAccessPage.tsx,timeline/PhaseAnalysisPanel.tsx,narration/NarrationPlayerPanel.tsx}`
- `docs/{AI_HANDOFF.md,CHANGELOG.md,DECISIONS.md,KNOWN_ISSUES.md,TASKS.md}`
Changes made:
- Added `GET /api/v1/dashboard/summary` returning real DB counts (`uploaded_videos_count`, `processed_videos_count`, `available_lessons_count`, `simulation_sessions_count`, `completed_sessions_count`, `recorded_simulations_count`, `recent_videos`, `recent_simulations`, `recent_activity`) and honest capability flags.
- Implemented server-side authorized Judge Demo profile (`judge_demo_enabled=False` default, configurable event name, profile label, ISO UTC expiry window, signed Ed25519 `"state": "JUDGE_DEMO"` tokens without mutating trial consumption or granting `admin_only` privileges, and automatic fail-closed fallback to standard 10h trial/license rules on expiration or disable).
- Transformed UI into a dark surgical healthcare design (`#060b14`/`#0b1322`, cyan `#06b6d4` / teal accents) with a collapsible 9-link sidebar (`Overview`, `Video Library`, `AI Learning Workspace`, `Live Simulation`, `Session Replay`, `Assessments`, `Educator Workspace`, `Documentation`, `Settings`), sticky header with global search, subtle `Judge Demo Edition` badge, and 10-step `GuidedDemoDrawer`.
- Added code-split `React.lazy` routes (`OverviewPage`, `LibraryPage` with search/status/source filters, tabbed `LessonWorkspacePage` keeping the video player primary, `SessionReplayPage`, `AssessmentsPage`, `EducatorWorkspacePage` clearly labeling faculty review workflows as `Planned`, `CapabilitiesRoadmapPage`, and updated `LicenseAccessPage`).
- Audited & refactored noisy amber warnings cleanly: removed raw filesystem checkpoint paths and redundant warning boxes from simulation & phase panels, retaining calm capability badges + `Capabilities & Roadmap` diagnostics + bottom educational disclaimer.
Dependencies added or removed: None.
Reason for modification: Upgrade Surgical AI v0.1 for clear, uninterrupted competition demonstration without compromising licensing or model honesty.
Testing performed:
- `E:\Surgical-AI\backend\.venv\Scripts\python.exe -m pytest backend/tests/test_api.py backend/tests/test_licensing.py backend/tests/test_reliability_7_2.py -v`: `19 passed in 65.79s` (with `3` Starlette status-constant deprecation warnings).
- `npm --prefix E:\Surgical-AI\frontend run build`: `tsc -b && vite build` passed in `6.90s` (`dist/assets/index-Ce95rzRi.js`, `324.58 kB` entry + lazy page chunks).
- Live HTTP checks against `http://127.0.0.1:8000/api/v1/dashboard/summary` and `/api/v1/licensing/status` returned HTTP `200` with live SQLite counts.
- Interactive Chromium UI walkthrough & fresh screenshots: **NOT TESTED** in this run because Google Chrome remote debugging (`DevToolsActivePort`) was inactive on the host.
Known issues:
- See `docs/KNOWN_ISSUES.md`.

---

## [0.1.0-milestone7.2] — Milestone 7, Stage 7.2: Reliability, Performance, Resource Management & Stress Testing

Date: 2026-11-28
Version: 0.1.0
Feature: Stage 7.2 Hardening (Subprocess Timeouts, Atomic Staging, Engine Disposal, Unmount Media Buffer Release, Reliability Test Suite, Empirical Synthetic Benchmarks)
Files created:
- `backend/tests/test_reliability_7_2.py`
Files modified:
- `backend/app/video_processing/ffmpeg_service.py`
- `backend/app/services/{video_service.py,processing_service.py,simulation_service.py}`
- `backend/app/main.py`
- `frontend/src/pages/LiveSimulationPage.tsx`
- `frontend/src/simulation/{SyncedSimulationTrackPanel.tsx,SimulationInstructorPanel.tsx}`
- `frontend/src/narration/NarrationPlayerPanel.tsx`
- `frontend/src/video-player/SurgicalVideoPlayer.tsx`
- `docs/{AI_HANDOFF.md,CHANGELOG.md,DECISIONS.md,KNOWN_ISSUES.md,TASKS.md}`
Changes made:
- Added bounded subprocess timeouts (`FFPROBE_TIMEOUT_SECONDS=60`, `THUMBNAIL_TIMEOUT_SECONDS=60`, `FRAME_EXTRACT_TIMEOUT_SECONDS=180`, `.webm` transcode `180s`, combined MP4 export `300s`) with `subprocess.TimeoutExpired` handling and partial `.jpg`/temp artifact cleanup on failure.
- Added atomic `.tmp` staging -> `.replace(...)` across `save_uploaded_video`, WebM-to-MP4 recording transcode, and `export_combined_simulation_video`, verified path-root confinement before opening export sources, and cleaned up `exports/sim_{id}_*` files during `delete_session`.
- Disposed async SQLAlchemy `engine` cleanly inside FastAPI lifespan `finally` shutdown.
- Released `<video>`, `<audio>`, offscreen capture `<canvas>` (`width/height = 0`), and `MediaRecorder` chunk buffers on unmount / `stopCamera` / `onstop`, and added missing-WAV `onError` caption-fallback messaging in `SyncedSimulationTrackPanel.tsx`.
- Added 4 comprehensive Stage 7.2 automated tests covering `65s` 720p frame capping (`<= 60` monotonic PTS), short-clip fallback, note preservation, corrupted/oversize/duplicate/timeout cleanup, `SHA-256` original recording immutability on combined MP4 export, missing-file `404` resilience across all endpoints, and SQLite persistence across engine dispose/re-init.
Dependencies added or removed: None.
Reason for modification: Complete Stage 7.2 reliability, resource cleanup, fault tolerance, and benchmark verification prior to Stage 7.3.
Testing & Empirical Benchmarks Performed (Windows-11-10.0.26300-SP0, Python 3.12.9, 12 CPUs, 15.34 GB RAM):
- `pytest` (`test_api.py` + `test_licensing.py` + `test_reliability_7_2.py`): `18 passed in 52.38s` (0 failures, 0 skips).
- `npm --prefix E:\Surgical-AI\frontend run build`: succeeded in `5.52s` (`dist/assets/index-Da4Pei3T.js`, `449.18 kB`).
- Empirical benchmarks (`benchmark_7_2.py`):
  - `short_4s_360p` (`0.07 MB`, `4.0s`): upload+auto-process `1182.5 ms`, probe `68.8 ms`, thumb `125.1 ms`, extract `4` frames `136.2 ms`, SAPI5 TTS (`10` segs) `6809.8 ms`.
  - `long_65s_720p` (`86.99 MB`, `65.0s`): upload+auto-process `2133.1 ms`, probe `80.8 ms`, thumb `171.8 ms`, extract `60` frames `1041.9 ms`, SAPI5 TTS (`10` segs) `4576.9 ms`.
  - Simulation combined MP4 export (`5s` MP4 + WAV + WebVTT): `370.6 ms` (`63.1 KB`).
  - API latency: `health` `44.47 ms`, `videos` `19.83 ms`, `sim/status` `206.53 ms`, `sim/curriculum` `337.94 ms`; `tracemalloc` peak `184.83 MB` (`99.15 MB` post-cleanup).
- Live HTTP sanity probe on `http://127.0.0.1:8000/api/v1/health` and `http://127.0.0.1:5173/`: both returned HTTP `200`.
- Interactive Chrome DevTools Stage 7.2 UI re-check: **NOT TESTED** in this run because Google Chrome remote debugging (`DevToolsActivePort`) was inactive.
Known issues:
- See `docs/KNOWN_ISSUES.md`.

---

## [0.1.0-public-release] — Public Product Release v0.1 (GitHub Publication, 10-Hour Trial & License Activation)

Date: 2026-11-28
Version: 0.1.0
Feature: Controlled Public Release v0.1 (Server-Side 10-Hour Cumulative Trial, Ed25519 Signed Entitlements, Hashed License Activation Keys, Rate Limiting, Central Access Control UI, Public Docs & Source-Available Draft)
Files created:
- `backend/app/licensing/__init__.py`, `backend/app/licensing/crypto.py`, `backend/app/licensing/policy.py`, `backend/app/licensing/db.py`, `backend/app/licensing/dependencies.py`
- `backend/app/models/licensing.py`, `backend/app/schemas/licensing.py`, `backend/app/services/licensing_service.py`, `backend/app/api/v1/licensing.py`
- `backend/tests/test_licensing.py`, `scripts/license_admin.py`
- `frontend/src/types/licensing.ts`, `frontend/src/licensing/LicensingContext.tsx`, `frontend/src/pages/LicenseAccessPage.tsx`
- `PROPOSED_LICENSE_DRAFT.md`, `CONTRIBUTING.md`, `SECURITY.md`, `docs/LICENSING.md`, `docs/TRIAL_ACCESS.md`
- `docs/screenshots/{lesson_library.png,lesson_workspace.png,live_simulation.png,trial_access_banner.png}`
Files modified:
- `.gitignore`, `.env.example`, `README.md`, `backend/requirements.txt`
- `backend/app/core/config.py`, `backend/app/main.py`, `backend/app/api/v1/{router.py,videos.py,instructor.py,annotations.py,knowledge.py,phases.py,simulation.py}`, `backend/tests/test_api.py`
- `frontend/src/{App.tsx,lib/api.ts,components/Layout.tsx,pages/LibraryPage.tsx,pages/LiveSimulationPage.tsx,simulation/SyncedSimulationTrackPanel.tsx,narration/NarrationPlayerPanel.tsx,ai-tutor/StudentQAPanel.tsx}`
- `docs/{AI_HANDOFF.md,ARCHITECTURE.md,CHANGELOG.md,DECISIONS.md,DEPENDENCIES.md,INSTALLATION.md,KNOWN_ISSUES.md,TASKS.md}`
Changes made:
- Built isolated server-side licensing authority (`storage/licensing/licensing_authority.db`) with `InstallationTrial` (`36,000s` allowance), `IssuedLicense` (HMAC-SHA256 hashed keys + last-4 hint only), `LicenseActivation` (device limits + transfer deactivation), and `LicenseAuditEvent`.
- Added Ed25519 private signing + public verification (`cryptography==50.0.2`), implausible heartbeat rejection (`<0s` or `>120s`), `15-minute` offline continuity limit, sliding-window rate limiting on `/activate` (`5/60s`, HTTP `429`), and authenticated `X-Admin-Token` routes plus `scripts/license_admin.py` CLI.
- Protected creation/AI/simulation routes via centralized `require_feature(...)` and UI `LicensingProvider` / `FeatureGateNotice` without deleting or hiding user videos, saved lessons, notes, or `.vtt` captions on trial expiration; added `Access & License` screen (`/license`).
- Prepared public GitHub repository hygiene, README screenshots, security policy, contribution guide, trial/licensing docs, and non-binding source-available `PROPOSED_LICENSE_DRAFT.md` awaiting owner approval.
Dependencies added or removed: Added `cryptography==50.0.2` (`cffi==2.1.1`, `pycparser==3.12`) to backend requirements & `.venv`.
Reason for modification: Prepare Surgical AI v0.1 for controlled public GitHub release with trial and license-key monetization/access foundation prior to Stage 7.2.
Testing performed:
- `E:\Surgical-AI\backend\.venv\Scripts\python.exe -m pytest E:\Surgical-AI\backend\tests -v`
- `npm --prefix E:\Surgical-AI\frontend run build`
- Browser acceptance test across `NOT_STARTED`, invalid key rejection, 10h Trial `Start`/`Pause`/reload persistence, `ACTIVE` workflow gates, valid key `ACTIVATED` unlock, and device deactivation (`0` console/page errors).
Test results:
- `pytest`: 14 passed in 39.51s (11 Milestone 1–7.1 tests + 3 deep licensing/security/post-licensing E2E tests; 0 failures/skips).
- `npm run build`: `tsc -b && vite build` succeeded in 7.92s (`dist/assets/index-B3DpO69C.js`, `448.68 kB`).
- Browser audit: All 4 acceptance phases passed with `0` console/page errors; ephemeral test key revoked cleanly afterward.
Known issues:
- See `docs/KNOWN_ISSUES.md`.

---

## [0.1.0-milestone7.1] — Milestone 7, Stage 7.1: End-to-End Integration Verification & Audio Sync Fix

Date: 2026-11-28
Version: 0.1.0
Feature: Stage 7.1 End-to-End Integration (13-Step Upload -> Simulation -> Replay -> Export Verification + Paused Replay `AbortError` Fix)
Files created: None
Files modified:
- `frontend/src/simulation/SyncedSimulationTrackPanel.tsx`, `frontend/src/narration/NarrationPlayerPanel.tsx`, `frontend/src/simulation/SimulationInstructorPanel.tsx`
- `docs/AI_HANDOFF.md`, `docs/CHANGELOG.md`, `docs/DECISIONS.md`, `docs/KNOWN_ISSUES.md`, `docs/TASKS.md`
Changes made:
- Executed full 13-step Stage 7.1 end-to-end verification covering uploaded video processing (`stage71_sample.mp4`), frame extraction & thumbnails, 7-stage curriculum lesson & WAV synthesis, sync callouts & spatial annotations, 4-part Q&A, 7-MCQ quiz scoring, live simulation recording, synchronized WAV narration + study notes/bookmarks, Post-Session Learning Mode replay/captions/seeking, and non-destructive combined MP4 export (`1,107,537` bytes).
- Fixed a Stage 7.1 integration race discovered during browser testing in `SyncedSimulationTrackPanel.tsx` where clicking individual segment `Replay` while `<video>` was paused or rapidly seeking threw HTML5 `AbortError` (from lockstep `useEffect` calling `pause()` / mid-load `currentTime`) and falsely displayed `"Unable to play WAV narration audio in browser."`; deferred initial `currentTime` assignment to `onLoadedMetadata`, added `manualPreviewIdRef`, and ignored expected `AbortError` rejections across `SyncedSimulationTrackPanel.tsx`, `NarrationPlayerPanel.tsx`, and `SimulationInstructorPanel.tsx`.
Dependencies added or removed: None.
Reason for modification: Complete Stage 7.1 end-to-end verification and fix discovered audio/seek integration defect before Stage 7.2.
Testing performed:
- `E:\Surgical-AI\backend\.venv\Scripts\python.exe -m pytest E:\Surgical-AI\backend\tests -v`
- `npm --prefix E:\Surgical-AI\frontend run build`
- 13-step live HTTP integration script (`verify_stage_7_1.py`) against `http://127.0.0.1:5173`
- 13-step Chromium browser walkthrough (`stage71_sample.mp4` upload through `Export Combined MP4`) + targeted re-test of paused `Replay` and seeking fix
Test results:
- `pytest`: 11 passed in 29.68s (0 failures, 0 skips).
- `npm run build`: `tsc -b && vite build` succeeded in 5.68s (`dist/assets/index-BDgctfQi.js`, `428.36 kB`).
- HTTP integration (`verify_stage_7_1.py`): Exited 0 (`STEP_1_UPLOAD_OK` .. `STEP_13_COMBINED_EXPORT_OK`, original video SHA-256 unchanged).
- Browser walkthrough + fix re-verification: All 13 steps passed; re-verification confirmed paused `Replay`, timeline seek inside/outside narration window, and play/pause produced zero `"Unable to play WAV narration audio in browser."` banners and zero JS console/page errors.
Known issues:
- See `docs/KNOWN_ISSUES.md` (minor async height shift when Q&A answer expands above Self-Check Quiz).

---

## [0.1.0-milestone6.2] — Milestone 6.1 & 6.2: Live Simulation Reliability & Synchronized Instructor Replay

Date: 2026-11-28
Version: 0.1.0
Feature: Milestone 6.1 Reliability Audit + Milestone 6.2 Synchronized Live Instructor Audio/Captions & Post-Session Learning Mode Replay
Files created:
- `frontend/src/simulation/SyncedSimulationTrackPanel.tsx`
Files modified:
- `backend/app/models/simulation.py`, `backend/app/database/session.py`, `backend/app/schemas/simulation.py`
- `backend/app/surgical_vision/instrument_adapter.py`, `backend/app/services/simulation_service.py`
- `backend/app/api/v1/simulation.py`, `backend/app/api/v1/videos.py`, `backend/tests/test_api.py`
- `frontend/src/types/simulation.ts`, `frontend/src/lib/api.ts`, `frontend/src/simulation/SimulationInstructorPanel.tsx`
- `frontend/src/pages/LiveSimulationPage.tsx`, `frontend/src/video-player/SurgicalVideoPlayer.tsx`, `frontend/src/pages/LessonWorkspacePage.tsx`
- `README.md`, `docs/AI_HANDOFF.md`, `docs/ARCHITECTURE.md`, `docs/CHANGELOG.md`, `docs/DECISIONS.md`, `docs/KNOWN_ISSUES.md`, `docs/TASKS.md`
Changes made:
- Hardened Milestone 6.1 reliability: added `simulation_type`, strict `manifest.json` schema/compatibility validation (`Instrument Detection Unavailable`), SHA-256 duplicate-frame prevention (`duplicate_frame_prevented`), raised retention to 360 frames (2+ minutes at up to 3 FPS), auto-closed camera tracks on `Stop & Finalize` / `beforeunload` / `pagehide` with `OverconstrainedError` fallback, session-gated note/Q&A panels, clickable Frame Inspector, chronological timeline events, and `GET /sessions/{id}/summary` Post-Session Educational Summary (without competency/safety scoring).
- Added Milestone 6.2 synchronized live narration & replay: created `SimulationNarrationSegment` model + `/curriculum`, `/narration`, `PATCH /narration/{seg_id}`, `/narration/{seg_id}/audio`, `/captions.vtt`, `/export-combined`, and `GET /api/v1/videos/{id}/simulation-sync` endpoints.
- Upgraded `SimulationInstructorPanel` (`LIVE SIMULATION MODE`) with spoken/muted toggle, 7-stage curriculum anatomy/instruments/rationale/terminology/study prompts, shared-clock WAV synthesis & live captions, pause/resume sync, speed controls, pause-on-ask, and timestamped bookmarks; upgraded `LiveSimulationPage` with synchronized `MediaRecorder` pause/resume and interrupted recording chunk recovery.
- Built `SyncedSimulationTrackPanel` and updated `SurgicalVideoPlayer` + `LessonWorkspacePage` (`POST-SESSION LEARNING MODE`) to replay recorded instructor WAV audio & closed captions in lockstep with video time, pause/resume, seek, and playback speed while keeping the original camera video and standalone `Generate Narrated Lesson` workflow non-destructive.
Dependencies added or removed: None.
Reason for modification: Complete Milestone 6.1 reliability hardening and Milestone 6.2 audio/video synchronization prior to Milestone 7.
Testing performed:
- `E:\Surgical-AI\backend\.venv\Scripts\python.exe -m pytest E:\Surgical-AI\backend\tests -v`
- `npm --prefix E:\Surgical-AI\frontend run build`
- Live HTTP integration script (`verify_live_m61_m62.py`) against `http://127.0.0.1:5173` verifying 7-stage curriculum, `Instrument Detection Unavailable`, duplicate prevention, `124.0s` frame timestamp, live WAV synthesis (`RIFF`), post-session summary, `.webm` transcode handoff, SHA-256 original video invariance after `lesson/generate`, FFmpeg combined MP4 export, and Milestone 5.1 regression.
- Full 9-step headless Chromium browser audit across `/simulation`, `/lessons/{recorded_video_id}`, and `/`.
Test results:
- `pytest`: 11 passed in 37.37s (0 failures, 0 skips).
- `npm run build`: `tsc -b && vite build` succeeded in 8.01s (`dist/assets/index-DpZJG3IO.js`, `427.39 kB`).
- Live HTTP check: Exited 0 (`M61_STATUS_AND_CURRICULUM_OK`, `DEDUP_AND_2MIN_FRAMES_OK`, `SUMMARY_OK`, `SYNC_REPLAY_EXPORT_AND_ORIGINAL_HASH_OK: 25415 bytes`, `CLEANUP_AND_M51_INTACT_OK`).
- Browser audit: Passed 2+ minute live simulation run (`02:14`, `88 saved / 8 dropped @ 1.5 FPS`), device switching (`I2404`, `HP Wide Vision HD Camera`, `OBS Virtual Camera`), synchronized `Pause -> REC PAUSED -> Resume`, Stage 2 WAV narration (`00:20–02:14`), Q&A + study note + bookmark, clickable Frame Inspector, auto-closed camera tracks, Post-Session Summary, reload persistence, Post-Session Learning Mode caption overlay & timeline seek (`00:20 -> 00:31`), non-destructive `Generate Narrated Lesson` (`10 segments`), clean deletion leaving `"Cholecystectomy-Gallbladder-SnapYT.App"` intact, and 0 JS console/page errors.
Known issues:
- See `docs/KNOWN_ISSUES.md`.

---

## [0.1.0-milestone6] — Milestone 6: Live Simulation Environment

Date: 2026-11-26
Version: 0.1.0
Feature: Milestone 6 Live Simulation (Webcam Interface, Session Lifecycle, Decoupled Low-FPS Pipeline, 4-Part Evidence, Curriculum-Guided Live Instructor, MediaRecorder Replay Handoff, Experimental 2D ArUco Interface)
Files created:
- `backend/app/models/simulation.py`
- `backend/app/schemas/simulation.py`
- `backend/app/surgical_vision/instrument_adapter.py`, `backend/app/surgical_vision/aruco_tracker.py`
- `backend/app/services/simulation_service.py`
- `backend/app/api/v1/simulation.py`
- `frontend/src/types/simulation.ts`
- `frontend/src/simulation/SimulationInstructorPanel.tsx`
- `frontend/src/pages/LiveSimulationPage.tsx`
- `docs/SIMULATION_ARUCO_GUIDE.md`
Files modified:
- `backend/app/database/session.py`, `backend/app/api/v1/router.py`, `backend/tests/test_api.py`
- `frontend/src/lib/api.ts`, `frontend/src/components/Layout.tsx`, `frontend/src/App.tsx`
- `docs/ARCHITECTURE.md`, `docs/DECISIONS.md`, `docs/KNOWN_ISSUES.md`, `docs/TASKS.md`, `docs/CHANGELOG.md`, `docs/AI_HANDOFF.md`
Changes made:
- Added persistent `SimulationSession`, `SimulationFrame`, and `SimulationEvent` SQLAlchemy ORM tables and full lifecycle APIs (`/api/v1/simulation/status`, `/sessions`, `/start`, `/pause`, `/resume`, `/stop`, `/frames`, `/frames/{fid}/image`, `/events`, `/ask`, `/recording`, `DELETE`).
- Added decoupled low-FPS frame ingestion pipeline with per-session non-blocking `asyncio.Lock` backpressure (`drop_when_busy_keep_latest`), paused-state drops, and bounded retention (`MAX_RETAINED_FRAMES_PER_SESSION = 120`).
- Added replaceable `CheckpointInstrumentAdapter` (`checkpoint_required` guard when `models/instruments/manifest.json` is absent) and `OpenCVArucoTracker` (`cv2.aruco.DICT_4X4_50`, normalized `[0..1]` 2D corners/center, `calibrated_3d_pose=False`) plus calibration documentation (`docs/SIMULATION_ARUCO_GUIDE.md`).
- Reused 4-part evidence reporting (`frame_captured`, `frame_inspected`, `ai_predictions`, `educator_verified`) across session details and live Q&A.
- Built `LiveSimulationPage` (MediaDevices permission/enumeration/selection/stop, FPS selector, 2D ArUco SVG overlay, elapsed timer, explicit-consent `MediaRecorder` local capture + FFmpeg transcode handoff into `Video` replay) and `SimulationInstructorPanel` (non-vision 7-stage curriculum reference, Web Speech controls, timestamped study notes, live Q&A).
Dependencies added or removed: None (`opencv-python==5.1.0.95` already includes `cv2.aruco`).
Reason for modification: Complete Milestone 6 local webcam/box-simulator training environment with honest AI boundaries and post-session video review integration.
Testing performed:
- `E:\Surgical-AI\backend\.venv\Scripts\python.exe -m pytest E:\Surgical-AI\backend\tests -v`
- `npm --prefix E:\Surgical-AI\frontend run build`
- Live HTTP smoke script against `http://127.0.0.1:5173` verifying Milestone 5.1 regression (`8d0d2a9f-164c-4260-a193-4c8ae90301a4`), `checkpoint_required`, ArUco ID 7 detection, concurrent `simulate_slow_ms=350` backpressure drop, study note + Q&A, `.webm` FFmpeg transcode handoff (`201 Created` + playable `200`/`206` stream), and clean deletion.
- Headless browser UI verification via `browser` subagent on `/simulation`, `/`, and `/lessons/8d0d2a9f-164c-4260-a193-4c8ae90301a4`.
Test results:
- `pytest`: 9 passed in 29.24s.
- `npm run build`: `tsc -b && vite build` succeeded in 7.27s (`dist/assets/index-DB_zLj2B.js`, `401.33 kB`).
- Live HTTP smoke script: Exit 0 (`M5_REGRESSION_OK`, `SIM_STATUS_OK`, `ARUCO_OK`, `BACKPRESSURE_OK`, `STUDY_NOTE_AND_QA_OK`, `RECORDING_HANDOFF_OK`, `CLEANUP_OK`).
- Browser audit: Navigation tabs, safety banner, camera device list/start/stop (`I2404` virtual camera), session create/start/pause/resume/stop, elapsed timer, Study Note + Q&A + 4-part evidence labels, reload persistence, delete (`204`), and 60/60 Milestone 5.1 frame thumbnails all passed with zero console/page errors.
Known issues:
- See `docs/KNOWN_ISSUES.md` (no trained `models/phase` or `models/instruments` checkpoints; ArUco 2D-only without calibration; standard `<video>` range abort log in Chromium).

---

## [0.1.0-milestone5.1] — Milestone 5.1: Reliability, Evidence Validation & Educational Quality Audit

Date: 2026-11-26
Version: 0.1.0
Feature: Milestone 5.1 Audit (Frame Thumbnail Fix, 4-Part Evidence Labels, Curriculum vs. Video-Grounded Separation, Anatomy & Quiz Audit, Live & Browser Verification)
Files created: None
Files modified:
- `backend/app/api/v1/videos.py`, `backend/app/database/session.py`, `backend/app/models/narration.py`, `backend/app/schemas/instructor.py`
- `backend/app/services/processing_service.py`, `backend/app/services/instructor_service.py`, `backend/app/annotations/service.py`
- `backend/app/medical_knowledge/seed_data.py`, `backend/app/medical_knowledge/retriever.py`, `backend/app/assessments/quiz_service.py`
- `backend/tests/test_api.py`
- `frontend/src/types/video.ts`, `frontend/src/pages/LibraryPage.tsx`, `frontend/src/pages/LessonWorkspacePage.tsx`, `frontend/src/timeline/SurgicalTimeline.tsx`
- `frontend/src/narration/NarrationPlayerPanel.tsx`, `frontend/src/ai-tutor/StudentQAPanel.tsx`, `frontend/src/assessments/SelfCheckQuizPanel.tsx`, `frontend/src/annotation-engine/AnnotationStudioPanel.tsx`
- `README.md`, `docs/ARCHITECTURE.md`, `docs/KNOWN_ISSUES.md`, `docs/DECISIONS.md`, `docs/TASKS.md`, `docs/CHANGELOG.md`, `docs/AI_HANDOFF.md`
Changes made:
- Diagnosed broken frame thumbnails (`404 Frame image missing from local storage` from pre-migration `E:\storage` directory), re-processed the 2:38 video cleanly into `E:\Surgical-AI\storage\frames\`, added `Cache-Control: no-cache` on `/thumbnail`, and added `onError` image fallbacks in `SurgicalTimeline` and `LibraryPage`.
- Added smart auto-processing interval for short videos (<15s) on upload.
- Replaced `"Visually Observed"` Q&A output with explicit 4-part evidence categories (`frame_extracted`, `frame_inspected`, `ai_predictions`, `educator_verified`) plus relevance-threshold out-of-scope refusal.
- Separated `curriculum_guided` (`is_video_timestamped=False`, `timestamp=0.0`) from `video_grounded` segments so 7 curriculum stages are never presented as video timestamps.
- Clarified Hepatocystic triangle vs. Calot's original 1891 triangle in `seed_data.py`, added `safety-evidence-vs-curriculum` chunk, added automatic seed content refresh in `ensure_seed_knowledge`, expanded quiz to 7 MCQs with live scoring and `localStorage` persistence, updated stale `"Milestone 2"` wording, and renamed `"Sync Phase Callouts"` to `"Sync Event Callouts"`.
Dependencies added or removed: None.
Reason for modification: Complete Milestone 5.1 reliability, evidence validation, and educational quality audit prior to Milestone 6.
Testing performed:
- `E:\Surgical-AI\backend\.venv\Scripts\python.exe -m pytest E:\Surgical-AI\backend\tests -v`
- `npm --prefix E:\Surgical-AI\frontend run build`
- Live integration test script against Vite + FastAPI (`8d0d2a9f-164c-4260-a193-4c8ae90301a4` 2:38 video + newly uploaded 4s synthetic MP4)
- Real browser inspection via `browser` subagent on `http://127.0.0.1:5173/lessons/8d0d2a9f-164c-4260-a193-4c8ae90301a4`
Test results:
- `pytest`: 8 passed in 23.86s.
- `npm run build`: `tsc -b && vite build` succeeded in 5.69s (`dist/assets/index-0D8ryml3.js`, `371.08 kB`).
- Live audit: 60/60 frame JPEGs returned `200 OK`, thumbnail returned `200 OK`, 61 events (`1 ingestion + 60 samples`, zero duplicates on reprocess), 10/10 narration WAVs verified (`RIFF`), 6/6 in-scope Q&A topics returned citations, out-of-scope Q&A refused cleanly (`refs=0`), 4s sample video auto-processed (`5` frames).
- Browser audit: All 60 frame `<img>` elements rendered (`112x64` px, 0 failed requests), frame click seeked player to `00:26`, `Play Narration` streamed HTTP `206` WAV, speed `1.25x` activated, all 4 Q&A evidence headings rendered, and quiz score `1/7 (14%)` persisted across reload.
Known issues:
- Standard `<video>` byte-range preloading logs an expected `net::ERR_ABORTED` on cancelled range requests during initial load/seek in Chromium network HUD.

---

## [0.1.0-ux-fix] — Storage Path Fix, Auto-FFmpeg Processing, and Full Curriculum + Whisper Narration

Date: 2026-11-26
Version: 0.1.0
Feature: Fixed `STORAGE_ROOT` path resolution, auto-processing on upload, video thumbnail poster, continuous 7-stage curriculum narration + optional `faster-whisper` audio grounding
Files created:
- `backend/app/narration/transcriber.py`
Files modified:
- `.env.example`, `backend/requirements.txt`, `backend/app/core/config.py`, `backend/app/api/v1/videos.py`, `backend/app/services/instructor_service.py`
- `frontend/src/video-player/SurgicalVideoPlayer.tsx`, `frontend/src/narration/NarrationPlayerPanel.tsx`
- `docs/DEPENDENCIES.md`, `docs/CHANGELOG.md`, `docs/AI_HANDOFF.md`
Changes made:
- Fixed `STORAGE_ROOT=../storage` resolving outside `E:\Surgical-AI` to `E:\storage`; normalized relative paths to `E:\Surgical-AI\storage`.
- Enabled automatic FFmpeg metadata probing, thumbnail generation, and timestamped frame extraction during upload.
- Added optional `faster-whisper` (`tiny`, CPU `int8`) audio-track transcription (`transcriber.py`) and upgraded `instructor_service.py` to deliver a full 7-stage curriculum-guided lesson (explicitly labeled as curriculum-guided when no CV phase checkpoint is installed) rather than a single placeholder message.
- Added `<video poster={thumbnail_url}>` and continuous auto-advance narration playback in `NarrationPlayerPanel.tsx`.
Dependencies added or removed:
- Added `faster-whisper==1.2.1` (+ `ctranslate2==4.9.1`, `onnxruntime==1.32.0`, `av==19.0.2`, `huggingface-hub==2.4.0`, `tokenizers==0.23.3`).
Reason for modification: User inspection feedback showed initial black video frame before play, `../storage` writing outside project root, and single generic narration segment when no CV checkpoint was installed.
Testing performed:
- `E:\Surgical-AI\backend\.venv\Scripts\python.exe -m pytest E:\Surgical-AI\backend\tests -v`
- `npm --prefix E:\Surgical-AI\frontend run build`
Test results:
- `pytest`: 7 passed in 18.39s.
- `npm run build`: `tsc -b && vite build` succeeded in 6.74s.
Known issues: None.

---

## [0.1.0-milestone5] — Milestone 5: Intelligent Highlighting

Date: 2026-11-26
Version: 0.1.0
Feature: Milestone 5 Intelligent Highlighting (Normalized Visual Annotation Engine, Spotlight Dimming, Live Canvas Zoom Panel, Uncertainty Callouts, Click-to-Annotate Studio)
Files created:
- `backend/app/models/annotation.py`
- `backend/app/schemas/annotation.py`
- `backend/app/annotations/service.py`
- `backend/app/api/v1/annotations.py`
- `frontend/src/annotation-engine/AnnotationOverlayRenderer.tsx`
- `frontend/src/annotation-engine/ZoomMagnifierPanel.tsx`
- `frontend/src/annotation-engine/AnnotationStudioPanel.tsx`
Files modified:
- `backend/app/models/video.py`, `backend/app/database/session.py`, `backend/app/api/v1/router.py`, `backend/tests/test_api.py`
- `frontend/src/types/video.ts`, `frontend/src/lib/api.ts`, `frontend/src/video-player/SurgicalVideoPlayer.tsx`, `frontend/src/pages/LessonWorkspacePage.tsx`
- `docs/TASKS.md`, `docs/CHANGELOG.md`, `docs/AI_HANDOFF.md`
Changes made:
- Added `VideoAnnotation` ORM model and strict Pydantic coordinate/source validation (`[0..1]` bounds; spatial types require target coordinates; `callout` handles missing localization without drawing misleading arrows; allowed sources restricted to `cv_detection`, `segmentation`, `verified_annotation`, `educator_callout`).
- Added `/api/v1/videos/{id}/annotations` CRUD, batch `/import`, and `/sync-callouts` endpoints.
- Built independent SVG/Canvas overlay renderer with arrows, boxes, polygon outlines, labels, SVG `<mask>` spotlight dimming, live `<canvas>` region magnifier (`ZoomMagnifierPanel`), uncertainty callout cards, and interactive click/drag coordinate capture on the video player.
Dependencies added or removed: None.
Reason for modification: Complete Milestone 5 deliverable (visually annotated surgical lessons synchronized with video timestamps).
Testing performed:
- `E:\Surgical-AI\backend\.venv\Scripts\python.exe -m pytest E:\Surgical-AI\backend\tests -v`
- `npm --prefix E:\Surgical-AI\frontend run build`
Test results:
- `pytest`: 7 passed in 20.66s (`test_visual_annotations_validation_and_sync_callouts` verified coordinate/target validation rejections, normalized arrow + zoom_panel creation, uncertainty callout sync, and deletion).
- `npm run build`: `tsc -b && vite build` succeeded in 6.38s (`dist/assets/index-DgV4ogjm.js`, `364.64 kB`).
Known issues: None.

---

## [0.1.0-milestone4] — Milestone 4: AI Surgical Instructor

Date: 2026-11-26
Version: 0.1.0
Feature: Milestone 4 AI Surgical Instructor (Cited Medical Knowledge RAG, Structured Lesson Builder, Offline Windows SAPI5 TTS, Timestamped Q&A, Self-Check Quiz)
Files created:
- `backend/app/models/knowledge.py`
- `backend/app/models/narration.py`
- `backend/app/medical_knowledge/embeddings.py`
- `backend/app/medical_knowledge/seed_data.py`
- `backend/app/medical_knowledge/retriever.py`
- `backend/app/narration/tts_engine.py`
- `backend/app/services/llm_adapter.py`
- `backend/app/assessments/quiz_service.py`
- `backend/app/schemas/instructor.py`
- `backend/app/services/instructor_service.py`
- `backend/app/api/v1/knowledge.py`
- `backend/app/api/v1/instructor.py`
- `frontend/src/narration/NarrationPlayerPanel.tsx`
- `frontend/src/ai-tutor/StudentQAPanel.tsx`
- `frontend/src/assessments/SelfCheckQuizPanel.tsx`
Files modified:
- `backend/requirements.txt`, `backend/app/core/config.py`, `backend/app/database/session.py`, `backend/app/models/video.py`, `backend/app/services/video_service.py`, `backend/app/api/v1/router.py`, `backend/tests/test_api.py`
- `frontend/src/types/video.ts`, `frontend/src/lib/api.ts`, `frontend/src/pages/LessonWorkspacePage.tsx`
- `docs/DEPENDENCIES.md`, `docs/DECISIONS.md`, `docs/TASKS.md`, `docs/CHANGELOG.md`, `docs/AI_HANDOFF.md`
Changes made:
- Installed `pyttsx3==2.99` (`comtypes==1.5.0`, `pywin32==312`) and implemented thread-safe Windows SAPI5 offline WAV synthesis (`WindowsSAPITTSAdapter` behind `TTSAdapter`).
- Added `KnowledgeChunk` (`pgvector` `Vector(384)` on Postgres + `JSON` cosine fallback on SQLite), seeded 13 cited educational chunks (WHO, SAGES, OpenStax CC BY 4.0, Cholec80 taxonomy), and added knowledge search, ingestion, and educator review endpoints (`/api/v1/knowledge*`).
- Added `OllamaLLMAdapter` with deterministic `GroundedTemplateAdapter` fallback, generating `before_video` (with non-institution-specific PPE checklist), `during_video`, `after_phase` recap, and `end_summary` segments plus self-check MCQs.
- Added `/api/v1/videos/{id}/lesson/generate`, `/lesson`, `/narration/{seg_id}/audio`, and `/ask` (distinguishing visually observed, AI predictions, established medical knowledge, and uncertain/unverified information).
- Built frontend `NarrationPlayerPanel`, `StudentQAPanel`, and `SelfCheckQuizPanel` integrated into `LessonWorkspacePage`.
Dependencies added or removed:
- Added `pyttsx3==2.99`, `comtypes==1.5.0`, `pypiwin32==223`, `pywin32==312`.
Reason for modification: Complete Milestone 4 deliverable (narrated, evidence-grounded surgical learning experience).
Testing performed:
- `E:\Surgical-AI\backend\.venv\Scripts\python.exe -m pytest E:\Surgical-AI\backend\tests -v`
- `npm --prefix E:\Surgical-AI\frontend run build`
Test results:
- `pytest`: 6 passed in 28.51s (including cited knowledge seeding & search, educator review status, lesson generation across all 4 stage types, real offline WAV TTS RIFF audio streaming, 4-part epistemic Q&A, and narration cleanup).
- `npm run build`: `tsc -b && vite build` succeeded in 6.88s (`dist/assets/index-ClX7A8sX.js`, `348.55 kB`).
Known issues:
- Ollama is not installed locally, so lesson generation uses `GroundedTemplateAdapter` by default until Ollama (`qwen2.5:3b-instruct`) is installed.

---

## [0.1.0-milestone3] — Milestone 3: Surgical Phase Recognition

Date: 2026-11-26
Version: 0.1.0
Feature: Milestone 3 Surgical Phase Recognition (Research repo audit, CPU PyTorch MS-TCN baseline, model-independent phase adapter, phase timeline UI)
Files created:
- `datasets/registry/datasets.json`
- `research/phase_recognition/train_mstcn_cholec80.py`
- `backend/app/phase_recognition/taxonomy.py`
- `backend/app/phase_recognition/mstcn.py`
- `backend/app/phase_recognition/base.py`
- `backend/app/phase_recognition/mstcn_adapter.py`
- `backend/app/schemas/phase.py`
- `backend/app/services/phase_service.py`
- `backend/app/api/v1/phases.py`
- `frontend/src/timeline/PhaseAnalysisPanel.tsx`
Files modified:
- `backend/requirements.txt`, `backend/app/core/config.py`, `backend/app/api/v1/router.py`, `backend/tests/test_api.py`
- `frontend/src/types/video.ts`, `frontend/src/lib/api.ts`, `frontend/src/pages/LessonWorkspacePage.tsx`
- `docs/RESEARCH_REFERENCES.md`, `docs/DATASETS.md`, `docs/DEPENDENCIES.md`, `docs/DECISIONS.md`, `docs/TASKS.md`, `docs/CHANGELOG.md`, `docs/AI_HANDOFF.md`
Changes made:
- Inspected upstream GitHub repos (`CAMMA-public/Surgical-Phase-Recognition`, `xmed-lab/SurgFormer`, `CAMMA-public/TF-Cholec80`, `CAMMA-public/cholect50`, `parsa-pourmand/surgical-tool-tracking`) and documented licenses, dependencies, weight status, and hardware/OS compatibility.
- Installed CPU-only `torch==2.15.0+cpu` and `torchvision==0.29.2+cpu` inside `backend/.venv`.
- Implemented Cholec80 7-phase taxonomy, `MSTCNPhasePipeline` (`MobileNetV3-Small + MS-TCN`), and `PhaseRecognitionAdapter` interface returning `checkpoint_required` when no validated weights exist in `models/phase/` (never fabricating predictions) and running CPU inference when a `manifest.json` + `.pt` checkpoint is present.
- Added `/api/v1/phases/models`, `/api/v1/videos/{id}/analyze-phases`, and `/api/v1/videos/{id}/phases/import` (verified human/dataset annotations), plus the interactive `PhaseAnalysisPanel` UI with proportional color-coded phase bar, confidence/uncertainty flags, and click-to-seek.
Dependencies added or removed:
- Added `torch==2.15.0+cpu`, `torchvision==0.29.2+cpu` (and transitive deps: `filelock`, `fsspec`, `jinja2`, `mpmath`, `networkx`, `setuptools`, `sympy`).
Reason for modification: Complete Milestone 3 deliverable (educational surgical phase timeline and model-independent inference architecture).
Testing performed:
- `E:\Surgical-AI\backend\.venv\Scripts\python.exe -m pytest E:\Surgical-AI\backend\tests -v`
- `npm --prefix E:\Surgical-AI\frontend run build`
Test results:
- `pytest`: 5 passed in 19.42s (verified `checkpoint_required` guard, verified annotation import + Cholec80 label normalization, and end-to-end CPU `MSTCNPhasePipeline` forward pass over FFmpeg-extracted frames measuring real CPU latency).
- `npm run build`: `tsc -b && vite build` succeeded in 8.13s (`dist/assets/index-5WQeqAc_.js`, `335.40 kB`).
Known issues:
- No pretrained Cholec80 phase weights are bundled in `models/phase/` yet (`status: checkpoint_required`); Colab/Kaggle GPU training is required to produce `mstcn_cholec80.pt`.

---

## [0.1.0-milestone2] — Milestone 2: Video Intelligence Foundation

Date: 2026-11-25
Version: 0.1.0
Feature: Milestone 2 Video Intelligence Foundation (FFmpeg probing, thumbnail generation, timestamped frame extraction, structured event timeline)
Files created:
- `backend/app/models/event.py`
- `backend/app/schemas/event.py`
- `backend/app/video_processing/ffmpeg_service.py`
- `backend/app/services/processing_service.py`
- `backend/app/api/v1/events.py`
- `frontend/src/timeline/SurgicalTimeline.tsx`
Files modified:
- `.env.example`, `backend/requirements.txt`, `backend/app/core/config.py`, `backend/app/database/session.py`, `backend/app/models/video.py`, `backend/app/schemas/video.py`, `backend/app/services/video_service.py`, `backend/app/api/v1/health.py`, `backend/app/api/v1/videos.py`, `backend/app/api/v1/router.py`, `backend/tests/test_api.py`
- `frontend/src/types/video.ts`, `frontend/src/lib/api.ts`, `frontend/src/stores/useLessonStore.ts`, `frontend/src/video-player/SurgicalVideoPlayer.tsx`, `frontend/src/pages/LibraryPage.tsx`, `frontend/src/pages/LessonWorkspacePage.tsx`
- `docs/DEPENDENCIES.md`, `docs/KNOWN_ISSUES.md`, `docs/INSTALLATION.md`, `docs/TASKS.md`, `docs/CHANGELOG.md`, `docs/AI_HANDOFF.md`
Changes made:
- Installed portable FFmpeg/FFprobe `9.1-essentials_build` to `E:\tools\ffmpeg\` and Milestone 2 CV packages (`ffmpeg-python`, `opencv-python`, `numpy`, `pillow`).
- Added FFprobe metadata extraction (`duration_seconds`, `fps`, `width`, `height`, `codec`), JPEG thumbnail generation, and single-pass `showinfo` `pts_time` timestamped frame extraction.
- Added `ExtractedFrame` and `SurgicalEvent` tables (with SQLite incremental column migration for `videos`) and endpoints for processing, thumbnail serving, frame listing/images, and timeline event CRUD.
- Added interactive `SurgicalTimeline` UI with clickable frame ticks, event markers, frame thumbnail strip, player seek synchronization, and timestamped study notes.
Dependencies added or removed:
- Added `ffmpeg-python==0.2.0`, `future==1.0.0`, `opencv-python==5.1.0.95`, `numpy==2.5.5`, `pillow==13.0.0`.
Reason for modification: Implement Milestone 2 deliverable (video processing and timestamped event timeline).
Testing performed:
- `E:\Surgical-AI\backend\.venv\Scripts\python.exe -m pytest E:\Surgical-AI\backend\tests -v`
- `npm --prefix E:\Surgical-AI\frontend run build`
Test results:
- `pytest`: 4 passed in 3.69s (including synthetic H.264 MP4 generation via FFmpeg, metadata probing, thumbnail JPEG validation, monotonically ordered frame extraction, user note persistence across reprocessing, and cascade deletion).
- `npm run build`: `tsc -b && vite build` succeeded in 5.35s (`dist/assets/index-jUU-2esS.js`, `325.63 kB`).
Known issues:
- `ffmpeg` is placed at `E:\tools\ffmpeg\` (auto-detected by backend) rather than global system `PATH`.
- Docker / PostgreSQL + pgvector not yet installed for Milestone 4.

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
