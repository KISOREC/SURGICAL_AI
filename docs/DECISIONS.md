# Technical Decisions — Surgical AI

## DEC-001: Python 3.12 Compatibility
- **Date:** 2026-11-24
- **Decision:** Target Python 3.11+ compatibility while running on the host's installed Python 3.12.9.
- **Reason:** Host environment has Python 3.12.9 (`py -0p` found no separate 3.11 runtime). Core Milestone 1 packages (`fastapi`, `uvicorn`, `sqlalchemy`, `pydantic`, `pytest`) fully support Python 3.12.

## DEC-002: Dual Database Support (SQLite Local Fallback + PostgreSQL/pgvector Target)
- **Date:** 2026-11-24
- **Decision:** Configure SQLAlchemy async engine to support `postgresql+asyncpg` (via `docker-compose.yml` with `pgvector/pgvector:pg16`) and default `.env.example` to `sqlite+aiosqlite:///./storage/surgical_ai.db` for immediate Milestone 1 local execution.
- **Reason:** Docker and PostgreSQL are not installed on the host yet. Using `aiosqlite` lets Milestone 1 run and pass tests immediately without blocking on Docker Desktop installation, while preserving full SQLAlchemy async compatibility for PostgreSQL + `pgvector` in Milestone 4.

## DEC-003: Virtual Environment and Storage Placement on `E:\`
- **Date:** 2026-11-24
- **Decision:** Place `backend/.venv`, uploaded videos, and future datasets/models strictly on `E:\Surgical-AI` and use `--no-cache-dir` for `pip` installs.
- **Reason:** Drive `C:\` had only ~4.3 GB free at project initialization (`E:\` had ~70.7 GB free).

## DEC-004: Deferred Heavyweight ML/CV Packages
- **Date:** 2026-11-24
- **Decision:** Defer installing `torch`, `ultralytics`, `faster-whisper`, `monai`, and `opencv-python` until their respective milestones (Milestones 2–4), starting Milestone 1 with core web, database, async file I/O, and testing dependencies.
- **Reason:** Keeps Milestone 1 lightweight, fast to reproduce, and avoids unnecessary disk consumption on a CPU-only laptop.

## DEC-005: HTTP Byte-Range Video Streaming
- **Date:** 2026-11-24
- **Decision:** Implement RFC 7233 `Range` / `206 Partial Content` streaming on `GET /api/v1/videos/{id}/stream` instead of buffering entire videos into memory.
- **Reason:** Surgical procedure videos can be hundreds of megabytes; chunked range streaming enables instant HTML5 seeking, playback speed changes, and low RAM overhead on 16 GB systems.

## DEC-006: Pure-PyTorch CPU MS-TCN Baseline Over Legacy TF1 / CUDA SurgFormer
- **Date:** 2026-11-26
- **Decision:** Implement a pure-PyTorch `MobileNetV3-Small + MS-TCN` adapter (`backend/app/phase_recognition/`) using CPU-only PyTorch (`2.15.0+cpu`), while keeping CAMMA TF1.14 and CUDA-dependent SurgFormer as research references only.
- **Reason:** Repository inspection confirmed `CAMMA-public/Surgical-Phase-Recognition` relies on legacy TensorFlow 1.14 + CUDA 10.1 (`CC BY-NC-SA 4.0`) and `xmed-lab/SurgFormer` requires compiling CUDA Deformable DETR operators (`models/ops/make.sh`) with weights targeting TMVP-SurVideo cardiac data. Pure-PyTorch MS-TCN runs deterministically on Windows CPU and requires no fabricated predictions when `models/phase/manifest.json` is absent.

## DEC-007: Dual Vector Column (pgvector + SQLite JSON) & Offline RAG Fallback
- **Date:** 2026-11-26
- **Decision:** Define `KnowledgeChunk.embedding` as `pgvector.sqlalchemy.Vector(384).with_variant(JSON(), "sqlite")`, paired with a deterministic CPU 384-D `LocalHashedSemanticEmbedder` and `OllamaLLMAdapter` -> `GroundedTemplateAdapter` fallback.
- **Reason:** Enables zero-Docker local offline RAG and TTS narration out of the box on Windows 11 CPU while retaining native PostgreSQL `pgvector` `<=>` cosine distance queries whenever Docker/Postgres is enabled, and optional local Ollama LLM enhancement without paid API keys.

## DEC-008: Strict Separation of Curriculum-Guided Mode, Video-Grounded Evidence, and 4 Evidence Categories
- **Date:** 2026-11-26
- **Decision:** Separate `curriculum_guided` narration segments (`is_video_timestamped=False`, `timestamp=0.0`) from `video_grounded` segments (`is_video_timestamped=True`), and replace generic `"Visually Observed"` Q&A output with four distinct evidence fields (`frame_extracted`, `frame_inspected`, `ai_predictions`, `educator_verified`).
- **Reason:** Milestone 5.1 audit identified that evenly spacing 7 curriculum stages across video duration could mislead learners into treating curriculum order as detected surgical phase boundaries, and that frame extraction alone does not constitute visual inspection.

## DEC-009: Non-Blocking Drop-When-Busy Live Simulation Pipeline & Local Browser Capture
- **Date:** 2026-11-26
- **Decision:** Keep all webcam `MediaDevices` and optional `MediaRecorder` access strictly inside the local browser UI, decouple the `<video>` preview from a low-FPS (1–3 FPS default, capped 5 FPS) offscreen `<canvas>` sampler with both frontend `inFlightRef` gating and backend per-session `asyncio.Lock` `drop_when_busy_keep_latest` backpressure (`MAX_RETAINED_FRAMES_PER_SESSION=360`), and restrict `OpenCVArucoTracker` (`DICT_4X4_50`) to uncalibrated 2D normalized coordinates while leaving `CheckpointInstrumentAdapter` in `checkpoint_required` (`Instrument Detection Unavailable`) state.
- **Reason:** Prevents backend inference/I/O latency or unbounded frame queues from stuttering live camera previews on CPU-only laptops, enforces privacy-first local capture with explicit recording consent, avoids claiming unvalidated surgical instrument detection or 3D pose estimation, and enables optional `.webm`/`.mp4` session recordings to transcode cleanly into the existing FFmpeg lesson library for replay.

## DEC-010: Separate Immutable Camera Video + Backend WAV Live Instructor Track Synchronization
- **Date:** 2026-11-28
- **Decision:** Record live curriculum-guided instructor explanations during simulation sessions via `SimulationNarrationSegment` (shared simulation clock `start_timestamp` / `end_timestamp`, backend Windows SAPI5 WAV audio stored under `storage/narration/sim_{session_id}/`, with text+caption fallback on TTS failure) separately from the original camera video (`storage/videos/{video_id}.mp4`) and separately from post-session `NarrationSegment` lesson generation, while providing on-demand WebVTT captions and FFmpeg-muxed MP4 export (`export-combined`).
- **Reason:** Browser `window.speechSynthesis` cannot reliably mux or export alongside `MediaRecorder` streams across browsers. Storing separate backend WAV segments indexed on the shared session clock guarantees deterministic seek/pause/resume/speed synchronization in Post-Session Learning Mode, preserves the original camera video untouched even when standalone lessons are regenerated, and cleanly supports optional combined MP4+captions export without overwriting source media.

## DEC-011: Ignore Transient HTML5 `AbortError` and Support Standalone Paused Segment Preview in Synced Playback
- **Date:** 2026-11-28
- **Decision:** Filter `DOMException` `AbortError` inside `.play().catch(...)` handlers across `SyncedSimulationTrackPanel.tsx`, `NarrationPlayerPanel.tsx`, and `SimulationInstructorPanel.tsx`, defer initial `<audio>.currentTime` seek until `onLoadedMetadata` when switching sources, and track explicit `manualPreviewIdRef` state in `SyncedSimulationTrackPanel` so clicking individual `Replay` while the video is paused plays cleanly without being immediately aborted by lockstep `useEffect` sync.
- **Reason:** Stage 7.1 end-to-end browser verification caught an integration race where clicking individual `Replay` on a paused video triggered `el.play()` followed immediately by `el.pause()` in `useEffect` (`isPlaying === false`) and aborted range seeks, falsely flashing `"Unable to play WAV narration audio in browser."`.

## DEC-012: Server-Side Ed25519 Licensing Authority, Isolated Authority DB & Source-Available Draft
- **Date:** 2026-11-28
- **Decision:** Enforce 10-hour (`36,000s`) cumulative trial accounting and license activation server-side inside a dedicated `licensing_authority.db` (`storage/licensing/`) separated from media storage, sign entitlement payloads with server-side Ed25519 private keys while verifying with the public key, hash activation keys at rest with HMAC-SHA256 (`LICENSE_KEY_PEPPER`), rate-limit `/activate` (`5/60s`), prepare a non-binding `PROPOSED_LICENSE_DRAFT.md` instead of auto-applying MIT/Apache/GPL, and gate new processing/simulation/authoring features cleanly while never deleting user videos/notes on expiry.
- **Reason:** A public GitHub repository exposes client code; relying on frontend timers or `localStorage` keys cannot prevent trivial bypasses. Keeping licensing authority, trial counters, hashed keys, and Ed25519 private keys strictly server-side establishes clean server-enforced boundaries and preserves owner commercial/redistribution rights pending formal license sign-off.

## DEC-013: Subprocess Timeouts, Atomic Media Staging, and Unmount Resource Release
- **Date:** 2026-11-28
- **Decision:** Enforce finite timeouts across all FFmpeg/FFprobe subprocess invocations (`60s` probe/thumb, `180s` frame extraction / `.webm` transcode, `300s` combined MP4 muxing), stage uploads and FFmpeg outputs through temporary `.tmp` paths before atomic `replace()`, dispose SQLAlchemy async engines on shutdown, and clear `<video>`, `<audio>`, offscreen capture `<canvas>`, and `MediaRecorder` chunk arrays on unmount/stop.
- **Reason:** Stage 7.2 reliability auditing showed un-bounded subprocesses, partial file writes on aborted uploads/exports, and retained client media buffers could orphan storage artifacts or hold memory across prolonged study/simulation sessions.

## DEC-014: Owner-Controlled Server-Side Judge Demonstration Profile & Healthcare SaaS Shell
- **Date:** 2026-11-28
- **Decision:** Implement authorized competition demonstration access strictly via backend `Settings` (`judge_demo_enabled=False` default, `judge_demo_profile_name`, `judge_demo_event_name`, optional ISO-8601 UTC `judge_demo_expires_at`, and `judge_demo_allowed_features`), issuing signed Ed25519 `JUDGE_DEMO` entitlements with `admin_only` routes permanently excluded and falling back cleanly to the existing 10-hour trial and license-key workflow upon disable/expiry; simultaneously consolidate developer/model checkpoint warnings out of primary workspaces into a dedicated `Capabilities & Roadmap` page inside the lazy-loaded 9-route sidebar shell.
- **Reason:** Judges need an uninterrupted, clear, product-grade showcase without weakening licensing integrity, hardcoding universal bypass keys, allowing query/localStorage spoofing, fabricating DB metrics, or claiming unvalidated model detections.
