# Architecture — Surgical AI (v0.1)

## Architectural Style

Modular Monolith (Local-first, CPU-compatible, model-provider independent).

```text
Surgical-AI/
├── frontend/     React + TypeScript + Vite student workspace
├── backend/      FastAPI modular monolith (API, services, adapters, DB)
├── research/     Offline training/evaluation templates (Colab/Kaggle)
├── models/       Exported local checkpoints & embedding models
├── datasets/     Dataset registry & local subset metadata
├── storage/      Local media storage (videos, thumbnails, frames, narration)
├── docs/         Living project memory, architecture, and handoff docs
└── scripts/      Setup and utility scripts
```

## Backend Module Boundaries (`backend/app/`)

- `api/v1/` — HTTP routers: `/health`, `/licensing` (trial/activation/admin), `/videos` (including `/videos/{id}/simulation-sync`), `/events`, `/phases`, `/knowledge`, `/lesson` & `/ask`, `/annotations`, `/simulation` (sessions, curriculum guide, live narration, `.vtt` captions, combined `.mp4` export, summary).
- `core/` — Pydantic settings (`Settings` with normalized `PROJECT_ROOT / storage` resolution and licensing configuration).
- `licensing/` — Asymmetric Ed25519 signing/verification (`crypto.py`), central feature entitlement matrix (`policy.py`), isolated `LicenseBase` DB engine (`db.py`), and FastAPI authorization dependencies (`dependencies.py`).
- `database/` — Async SQLAlchemy engine (`pgvector` on Postgres, JSON vector fallback on SQLite) and incremental SQLite column migrations (`surgical_ai.db` kept separate from `licensing_authority.db`).
- `models/` — App ORM models (`Video`, `ExtractedFrame`, `SurgicalEvent`, `KnowledgeChunk`, `NarrationSegment`, `VideoAnnotation`, `SimulationSession`, `SimulationFrame`, `SimulationEvent`, `SimulationNarrationSegment`) and License Authority ORM (`InstallationTrial`, `IssuedLicense`, `LicenseActivation`, `LicenseAuditEvent`).
- `schemas/` — Pydantic request/response contracts with strict coordinate, manifest, and entitlement validation.
- `services/` — Video ingestion/range streaming (`video_service.py`), FFmpeg orchestration (`processing_service.py`), phase orchestration (`phase_service.py`), LLM adapters (`llm_adapter.py`), AI surgical instructor (`instructor_service.py`), live simulation + sync export orchestration (`simulation_service.py`), and server-side trial/license authority (`licensing_service.py`).
- `video_processing/` — Portable FFmpeg/FFprobe metadata probing, JPEG thumbnail generation, and single-pass `pts_time` frame extraction (`ffmpeg_service.py`).
- `phase_recognition/` — Cholec80 7-phase taxonomy, pure-PyTorch `MobileNetV3-Small + MS-TCN` baseline, and `PhaseRecognitionAdapter` (`checkpoint_required` guard).
- `annotations/` — Normalized `[0..1]` overlay persistence and non-spatial uncertainty callouts (`service.py`).
- `narration/` — Pluggable offline Windows SAPI5 TTS (`tts_engine.py`) and optional `faster-whisper` audio transcription (`transcriber.py`).
- `medical_knowledge/` — Cited seed curriculum, 384-D semantic embedder, and dual-dialect RAG retrieval.
- `assessments/` — Curriculum-aligned self-check MCQ generator (`quiz_service.py`).
- `surgical_vision/` — Milestone 6/6.1 live simulation adapters: manifest-validated `CheckpointInstrumentAdapter` (`Instrument Detection Unavailable` / `checkpoint_required` guard) and experimental 2D OpenCV `OpenCVArucoTracker` (`DICT_4X4_50`).

## Frontend Module Boundaries (`frontend/src/`)

- `components/` — Layout shell (`Lesson Library` & `Live Simulation` tabs, educational disclaimer & API health badge), video upload card.
- `pages/` — `LibraryPage` (upload & lesson cards with thumbnail fallback), `LessonWorkspacePage` (`POST-SESSION LEARNING MODE` when opening recorded simulations), and `LiveSimulationPage` (`LIVE SIMULATION MODE`, `MediaDevices` camera switch/cleanup, clickable frame inspector, `MediaRecorder` pause/resume sync & interrupted recording recovery, Post-Session Summary card).
- `video-player/` — `SurgicalVideoPlayer` with Range streaming, poster thumbnail, synchronized caption overlay, speed control, and seek synchronization.
- `annotation-engine/` — Independent SVG/Canvas overlay renderer (`AnnotationOverlayRenderer`), live `<canvas>` region magnifier (`ZoomMagnifierPanel`), and click-to-annotate studio (`AnnotationStudioPanel`).
- `narration/` — `NarrationPlayerPanel` separating Video-Grounded vs. 7-Stage Curriculum-Guided narration with continuous WAV playback & error handling.
- `timeline/` — `PhaseAnalysisPanel` and `SurgicalTimeline` (frame strip with fallback, event counts, study notes).
- `ai-tutor/` — `StudentQAPanel` displaying 4 distinct evidence categories (`Frame Extracted`, `Frame Inspected`, `AI Prediction`, `Educator Verified`) + cited knowledge + uncertainty.
- `simulation/` — `SimulationInstructorPanel` (live spoken/muted WAV narration logged to the shared simulation clock, pause-on-ask, study notes & bookmarks, session-gated forms) and `SyncedSimulationTrackPanel` (Post-Session Learning Mode synchronized audio/captions replay).

## Milestone 6.2 Audio/Video Synchronization & Storage Architecture

- **Shared Simulation Clock (`elapsed_seconds`):** Live camera frames, study notes/bookmarks, and `SimulationNarrationSegment` rows (`start_timestamp`, `end_timestamp`) all reference the same simulation elapsed clock (pausing cleanly when the session pauses).
- **Separate Immutable Streams:**
  - Stream A (Original Camera Video): `storage/videos/{video_id}.mp4` (never overwritten by narration regeneration).
  - Stream B (Instructor Narration Audio): `storage/narration/sim_{session_id}/seg_{idx}.wav` (plus `tts_error` fallback retaining captions/timestamps if speech synthesis fails).
  - Stream C/D/E: `SimulationNarrationSegment` transcripts/captions (`.vtt` export), `SimulationEvent` / `SurgicalEvent` study notes & bookmarks, and `VideoAnnotation` overlays.
  - Optional On-Demand Combined Deliverable: `storage/videos/exports/sim_{session_id}_combined.mp4` generated via FFmpeg (`adelay` + `amix` + `mov_text` soft subtitles) without touching the original camera video.
- `assessments/` — `SelfCheckQuizPanel` with persistent `localStorage` scoring and educational references.
- `stores/` — Zustand playback state (`useLessonStore`).
- `lib/` — Typed Axios API client and media URL helpers.
