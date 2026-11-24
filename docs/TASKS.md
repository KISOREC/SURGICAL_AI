# Tasks — Surgical AI v0.1

## Completed Tasks

- [x] Inspect host hardware, OS, Python, Node.js, Git, GPU, and disk space
- [x] Initialize Git repository and modular directory tree
- [x] Create mandatory documentation and AI handoff files
- [x] **Milestone 1 — Foundation:**
  - [x] Create FastAPI backend skeleton (`core`, `database`, `models`, `schemas`, `services`, `api/v1`)
  - [x] Install initial CPU-first backend dependencies in `backend/.venv`
  - [x] Implement `GET /api/v1/health` endpoint (DB check, storage check, FFmpeg check, educational disclaimer)
  - [x] Implement video upload (`POST /api/v1/videos/upload`), listing (`GET /api/v1/videos`), metadata retrieval/update (`GET`/`PATCH /api/v1/videos/{id}`), deletion (`DELETE /api/v1/videos/{id}`), and RFC 7233 byte-range streaming (`GET`/`HEAD /api/v1/videos/{id}/stream`)
  - [x] Create React + TypeScript + Vite + Tailwind frontend skeleton
  - [x] Install frontend npm dependencies and generate `package-lock.json`
  - [x] Implement upload card, lesson library, lesson workspace, and HTML5 video player (play, pause, seek, ±10s skip, playback speed 0.5x–2x, duration/time display, mute, fullscreen)
  - [x] Run automated backend `pytest` suite (`3 passed`), TypeScript/Vite build (`vite build`), and live server + proxy verification

## Current Tasks

- [ ] **Milestone 2 — Video Intelligence Foundation (Next):**
  - [ ] Install FFmpeg on Windows (`E:\` or `winget`) and verify `ffmpeg -version` / `ffprobe -version`
  - [ ] Implement `backend/app/video_processing/` service for metadata probing (duration, FPS, resolution), thumbnail generation, and timestamped frame extraction
  - [ ] Add `SurgicalEvent` ORM model and event storage APIs
  - [ ] Build frontend event timeline UI (`frontend/src/timeline/`)

## Pending Tasks (Milestones 3–7)

- [ ] **Milestone 3:** Research CAMMA & SurgFormer repositories, evaluate dataset access, implement model-independent phase inference adapter and phase timeline
- [ ] **Milestone 4:** Set up PostgreSQL + pgvector (`docker-compose.yml`), build cited medical knowledge ingestion & RAG, implement structured surgical instructor explanations and pluggable offline TTS narration
- [ ] **Milestone 5:** Build normalized-coordinate visual annotation engine (arrows, labels, boxes, outlines, zoom panels) synchronized with narration
- [ ] **Milestone 6:** Experimental live webcam/simulator capture decoupled from inference pipeline + optional ArUco tracking
- [ ] **Milestone 7:** End-to-end testing, timestamp accuracy validation, offline verification, educator review workflow, v0.1 release prep

## Blocked Tasks

- *None* (Note: Milestone 2 requires installing FFmpeg; Milestone 4 pgvector RAG requires PostgreSQL + pgvector via Docker or native Windows Postgres).

## Future Improvements (Post-v0.1)

- Three.js / React Three Fiber interactive 3D anatomy viewer
- Learning analytics dashboard with Recharts
- Google Colab / Kaggle training notebooks for MS-TCN / SurgFormer baselines
