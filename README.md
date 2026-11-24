# Surgical AI (v0.1)

**AI-Powered Surgical Education and Video Understanding Platform**

> [!IMPORTANT]
> Surgical AI is strictly an **educational and simulation-training system** designed for undergraduate medical students (MBBS), medical educators, and surgical simulation trainees. It must **never** be presented or used as a real-operation clinical navigation system or as a substitute for qualified surgical supervision.

## Project Definition

Surgical AI transforms recorded surgical procedures and simulation sessions into interactive, narrated, visually annotated learning experiences. Rather than acting as a passive video player, it combines structured video processing, temporal phase analysis, evidence-grounded medical knowledge retrieval (RAG), educational narration (TTS), and synchronized visual annotations.

## Core Features (v0.1 Roadmap)

1. **Surgical Video Ingestion (Milestone 1 — Active)**
   - Upload MP4/MOV surgical or simulation videos.
   - Maintain video metadata and reopen previously uploaded lessons.
   - HTML5 playback with play, pause, seek, playback speed control, and duration display.
2. **Video Intelligence Foundation (Milestone 2 — Pending)**
   - FFmpeg frame extraction, thumbnail generation, timestamp preservation, and event timeline.
3. **Surgical Phase Recognition (Milestone 3 — Pending)**
   - Modular phase inference adapter with confidence, timestamps, and uncertainty reporting.
4. **AI Surgical Instructor & RAG (Milestone 4 — Pending)**
   - Structured pre-video, mid-procedure, phase-summary, and end-of-lesson teaching backed by verified medical references (`pgvector`) and offline TTS narration.
5. **Intelligent Video Highlighting (Milestone 5 — Pending)**
   - Normalized coordinate overlay renderer (arrows, bounding boxes, outlines, zoom panels) driven strictly by CV/verified annotations—never hallucinated by an LLM.
6. **Live Simulation Input (Milestone 6 — Pending)**
   - Experimental webcam/endoscopic simulator capture decoupled from inference pipelines.

## Technology Stack

- **Frontend:** React, TypeScript, Vite, Tailwind CSS, React Router, TanStack Query, Zustand, Lucide React
- **Backend:** Python, FastAPI, Pydantic, SQLAlchemy, Alembic, PostgreSQL + pgvector (with local SQLite fallback for zero-Docker CPU development)
- **Computer Vision & Audio (Incremental):** OpenCV, FFmpeg, PyTorch (CPU-first), faster-whisper, pluggable offline TTS
- **Local AI (Optional):** Ollama + quantized instruct model + lightweight BGE embeddings

## Architecture Overview

Surgical AI follows a **local-first, modular monolithic architecture**:
- `frontend/` — React + TypeScript student learning workspace
- `backend/` — FastAPI REST API, database layer, video ingestion, and modular AI/CV adapters
- `research/` — Offline notebooks and experiments (Colab/Kaggle GPU research kept separate from production runtime)
- `datasets/` — Dataset registry and metadata (no unauthorized redistribution)
- `models/` — Local checkpoints and model documentation
- `storage/` — Uploaded videos, thumbnails, extracted frames, and narration audio
- `docs/` — Living engineering and AI handoff documentation

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for details.

## Installation & How to Run

See [docs/INSTALLATION.md](docs/INSTALLATION.md) for verified environment setup, exact commands, and Windows CPU-first guidelines.

## Project Status & Limitations

- **Current Milestone:** Milestone 1 — Foundation
- **Limitations:** No pretrained surgical phase/instrument models or clinical datasets are bundled by default. Predictions require validated model checkpoints. Local environment currently runs CPU-only without Docker/FFmpeg preinstalled on `PATH`.

## References

See [docs/RESEARCH_REFERENCES.md](docs/RESEARCH_REFERENCES.md) and [docs/DATASETS.md](docs/DATASETS.md).
