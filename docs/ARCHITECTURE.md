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

- `api/v1/` — HTTP routers: `/health`, `/videos`, `/events`, `/phases`, `/knowledge`, `/lesson` & `/ask`, `/annotations`, `/simulation`.
- `core/` — Pydantic settings (`Settings` with normalized `PROJECT_ROOT / storage` resolution) and configuration.
- `database/` — Async SQLAlchemy engine (`pgvector` on Postgres, JSON vector fallback on SQLite) and incremental SQLite column migrations.
- `models/` — ORM models: `Video`, `ExtractedFrame`, `SurgicalEvent`, `KnowledgeChunk`, `NarrationSegment`, `VideoAnnotation`, `SimulationSession`, `SimulationFrame`, `SimulationEvent`.
- `schemas/` — Pydantic request/response contracts with strict coordinate and source validation.
- `services/` — Video ingestion/range streaming (`video_service.py`), FFmpeg orchestration (`processing_service.py`), phase orchestration (`phase_service.py`), LLM adapters (`llm_adapter.py`), AI surgical instructor (`instructor_service.py`), and live simulation session orchestration (`simulation_service.py`).
- `video_processing/` — Portable FFmpeg/FFprobe metadata probing, JPEG thumbnail generation, and single-pass `pts_time` frame extraction (`ffmpeg_service.py`).
- `phase_recognition/` — Cholec80 7-phase taxonomy, pure-PyTorch `MobileNetV3-Small + MS-TCN` baseline, and `PhaseRecognitionAdapter` (`checkpoint_required` guard).
- `annotations/` — Normalized `[0..1]` overlay persistence and non-spatial uncertainty callouts (`service.py`).
- `narration/` — Pluggable offline Windows SAPI5 TTS (`tts_engine.py`) and optional `faster-whisper` audio transcription (`transcriber.py`).
- `medical_knowledge/` — Cited seed curriculum, 384-D semantic embedder, and dual-dialect RAG retrieval.
- `assessments/` — Curriculum-aligned self-check MCQ generator (`quiz_service.py`).
- `surgical_vision/` — Milestone 6 live simulation adapters: replaceable `CheckpointInstrumentAdapter` (`checkpoint_required` guard) and experimental 2D OpenCV `OpenCVArucoTracker` (`DICT_4X4_50`).

## Frontend Module Boundaries (`frontend/src/`)

- `components/` — Layout shell (`Lesson Library` & `Live Simulation` tabs, educational disclaimer & API health badge), video upload card.
- `pages/` — `LibraryPage` (upload & lesson cards with thumbnail fallback), `LessonWorkspacePage`, and `LiveSimulationPage` (`MediaDevices` webcam workspace, decoupled frame sampler, `MediaRecorder` recording handoff).
- `video-player/` — `SurgicalVideoPlayer` with Range streaming, poster thumbnail, speed control, and seek synchronization.
- `annotation-engine/` — Independent SVG/Canvas overlay renderer (`AnnotationOverlayRenderer`), live `<canvas>` region magnifier (`ZoomMagnifierPanel`), and click-to-annotate studio (`AnnotationStudioPanel`).
- `narration/` — `NarrationPlayerPanel` separating Video-Grounded vs. 7-Stage Curriculum-Guided narration with continuous WAV playback & error handling.
- `timeline/` — `PhaseAnalysisPanel` and `SurgicalTimeline` (frame strip with fallback, event counts, study notes).
- `ai-tutor/` — `StudentQAPanel` displaying 4 distinct evidence categories (`Frame Extracted`, `Frame Inspected`, `AI Prediction`, `Educator Verified`) + cited knowledge + uncertainty.
- `simulation/` — `SimulationInstructorPanel` providing live 4-part evidence state, non-vision 7-stage Curriculum-Guided reference with Web Speech narration controls, study notes, and live Q&A.
- `assessments/` — `SelfCheckQuizPanel` with persistent `localStorage` scoring and educational references.
- `stores/` — Zustand playback state (`useLessonStore`).
- `lib/` — Typed Axios API client and media URL helpers.
