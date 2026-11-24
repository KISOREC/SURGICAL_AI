# Architecture — Surgical AI (v0.1)

## Architectural Style

Modular Monolith (Local-first, CPU-compatible, model-provider independent).

```text
Surgical-AI/
├── frontend/     React + TypeScript + Vite student workspace
├── backend/      FastAPI modular monolith (API, services, adapters, DB)
├── research/     Offline training/evaluation experiments (Colab/Kaggle)
├── models/       Exported local checkpoints & embedding models
├── datasets/     Dataset registry & local subset metadata
├── storage/      Local media storage (videos, thumbnails, frames, narration)
├── docs/         Living project memory, architecture, and handoff docs
└── scripts/      Setup and utility scripts
```

## Backend Module Boundaries (`backend/app/`)

- `api/v1/` — HTTP routers (`/health`, `/videos`, and future `/events`, `/narration`, `/knowledge`).
- `core/` — Pydantic settings, logging, and application configuration.
- `database/` — Async SQLAlchemy engine, session dependency, and base declarative models.
- `models/` — ORM models (`Video`, and future `SurgicalEvent`, `KnowledgeChunk`, `Annotation`).
- `schemas/` — Pydantic request/response contracts.
- `services/` — Business logic orchestration (e.g., video ingestion, file validation, HTTP Range streaming).
- `video_processing/` — FFmpeg metadata probing, thumbnail generation, frame extraction (Milestone 2).
- `surgical_vision/` — Instrument detection/tracking adapters (Milestone 3/5/6).
- `phase_recognition/` — Model-independent phase inference adapters (Milestone 3).
- `annotations/` — Normalized coordinate annotation storage and verification metadata (Milestone 5).
- `narration/` — Lesson scripting and pluggable offline TTS engine (Milestone 4).
- `medical_knowledge/` — Cited RAG ingestion & pgvector retrieval (Milestone 4).
- `assessments/` — Post-lesson review questions and student Q&A (Milestone 4+).

## Frontend Module Boundaries (`frontend/src/`)

- `components/` — Reusable UI primitives and layout shells.
- `pages/` — Route-level views (Library / Upload, Lesson Workspace).
- `video-player/` — HTML5 video player with Range streaming, playback speed, seek, and duration controls.
- `annotation-engine/` — Canvas/SVG normalized coordinate overlay renderer (Milestone 5).
- `narration/` — Synchronized audio player, speed control, and transcript view (Milestone 4).
- `timeline/` — Interactive surgical phase & event timeline (Milestone 2/3).
- `ai-tutor/` — Structured instructor explanations and Q&A panel (Milestone 4).
- `assessments/` — Post-phase checks and end-of-lesson review (Milestone 4+).
- `stores/` — Zustand client state (active video, playback timestamp, UI toggles).
- `lib/` — Typed Axios API client and formatters.

## Data Flow (Milestone 1)

1. Client uploads `.mp4` or `.mov` to `POST /api/v1/videos/upload` (multipart/form-data).
2. Backend validates file extension, content type, and size limit; streams file safely to `storage/videos/`.
3. Backend persists `Video` record in database (metadata, relative storage path, size, status).
4. Client lists lessons via `GET /api/v1/videos` and streams video via `GET /api/v1/videos/{id}/stream` with HTTP `206 Partial Content` byte-range support for smooth seeking.
