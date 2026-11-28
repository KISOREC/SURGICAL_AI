# Surgical AI (v0.1)

**AI-Powered Surgical Education and Video Understanding Platform**

> [!IMPORTANT]
> Surgical AI is strictly an **educational and simulation-training system** designed for undergraduate medical students (MBBS), medical educators, and surgical simulation trainees. It must **never** be presented or used as a real-operation clinical navigation system or as a substitute for qualified surgical supervision.

## Project Definition

Surgical AI transforms recorded surgical procedures and simulation sessions into interactive, narrated, visually annotated learning experiences. Rather than acting as a passive video player, it combines structured video processing, temporal phase analysis, evidence-grounded medical knowledge retrieval (RAG), educational narration (TTS), and synchronized visual annotations.

## Core Features (v0.1 Status)

1. **Surgical Video Ingestion (Milestone 1 — Complete)**
   - Upload MP4/MOV surgical or simulation videos with automatic FFmpeg processing.
   - Maintain video metadata and reopen previously uploaded lessons.
   - HTML5 playback with thumbnail poster, play/pause, seek, ±10s skip, and `0.5x`–`2x` speed control.
2. **Video Intelligence Foundation (Milestone 2 — Complete)**
   - Portable FFmpeg/FFprobe metadata probing, thumbnail generation, timestamped frame extraction (`pts_time`), study notes, and interactive event timeline.
3. **Surgical Phase Recognition (Milestone 3 — Complete)**
   - Model-independent `PhaseRecognitionAdapter` (`MobileNetV3-Small + MS-TCN` CPU PyTorch baseline) with honest `checkpoint_required` guard when weights are absent, plus verified phase annotation import.
4. **AI Surgical Instructor & RAG (Milestone 4 — Complete)**
   - Cited open-educational medical knowledge base (`pgvector` + SQLite cosine fallback), **Curriculum-Guided Mode** (7 stages, non-timestamped) vs. **Video-Grounded Mode**, optional `faster-whisper` audio transcription, offline Windows SAPI5 TTS narration, timestamped Q&A with 4-part evidence labeling (`Frame Extracted`, `Frame Inspected`, `AI Prediction`, `Educator Verified`), and persistent scored self-check quizzes.
5. **Intelligent Video Highlighting (Milestone 5 — Complete)**
   - Independent SVG/Canvas overlay renderer supporting normalized `[0..1]` arrows, bounding boxes, outlines, spotlight dimming, live `<canvas>` zoom magnification, non-spatial uncertainty callouts, and click-to-annotate authoring.
6. **Live Simulation & Synchronized Instructor Replay (Milestones 6, 6.1 & 6.2 — Complete)**
   - Browser `MediaDevices` webcam capture decoupled from low-FPS (1–3 FPS default, 5 FPS max) frame sampling, duplicate-frame prevention, and bounded 360-frame retention.
   - `SimulationSession` lifecycle, clickable Live Frame Inspector, Post-Session Educational Summary, honest `Instrument Detection Unavailable` checkpoint guard, and experimental 2D-only ArUco tracking (`DICT_4X4_50`).
   - Synchronized live curriculum-guided WAV narration (`SimulationNarrationSegment`) sharing the simulation clock, interrupted recording recovery, Post-Session Learning Mode synchronized video + audio + closed caption replay, WebVTT captions export, and non-destructive combined MP4 export.

## Technology Stack

- **Frontend:** React 18, TypeScript, Vite 6, Tailwind CSS 4, React Router, TanStack Query, Zustand, Lucide React
- **Backend:** Python 3.12 (3.11+ compatible), FastAPI, Pydantic, SQLAlchemy 2 (async), Alembic, PostgreSQL + pgvector (with local SQLite fallback for zero-Docker CPU development)
- **Computer Vision & Audio:** OpenCV, FFmpeg/FFprobe, PyTorch CPU (`2.15.0+cpu`), TorchVision, `faster-whisper`, Windows SAPI5 offline TTS (`pyttsx3`)
- **Local AI (Optional):** Ollama (`qwen2.5:3b-instruct`) + deterministic 384-D semantic RAG fallback

## Architecture Overview

Surgical AI follows a **local-first, modular monolithic architecture**:
- `frontend/` — React + TypeScript student learning workspace
- `backend/` — FastAPI REST API, database layer, video ingestion, and modular AI/CV adapters
- `research/` — Offline training/evaluation templates (Colab/Kaggle GPU research kept separate from production runtime)
- `datasets/` — Dataset registry and metadata (no unauthorized redistribution)
- `models/` — Local checkpoints and model documentation
- `storage/` — Uploaded videos, thumbnails, extracted frames, and narration audio
- `docs/` — Living engineering and AI handoff documentation

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for details.

## Installation & How to Run

See [docs/INSTALLATION.md](docs/INSTALLATION.md) for verified environment setup, exact commands, and Windows CPU-first guidelines.

## Project Status & Limitations

- **Current Milestone:** Milestones 6, 6.1 & 6.2 — Live Simulation & Synchronized Replay (**Complete**; ready for **Milestone 7**)
- **Limitations:** No pretrained surgical phase or instrument checkpoints are bundled by default (`status: checkpoint_required`). Local environment runs CPU-only without Docker or Ollama preinstalled; `pgvector` uses the SQLite JSON vector fallback until PostgreSQL is enabled.

## References

See [docs/RESEARCH_REFERENCES.md](docs/RESEARCH_REFERENCES.md) and [docs/DATASETS.md](docs/DATASETS.md).
