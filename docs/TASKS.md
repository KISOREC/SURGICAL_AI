# Tasks — Surgical AI v0.1

## Completed Tasks

- [x] Inspect host hardware, OS, Python, Node.js, Git, GPU, and disk space
- [x] Initialize Git repository and modular directory tree
- [x] Create mandatory documentation and AI handoff files
- [x] **Milestone 1 — Foundation:**
  - [x] Create FastAPI backend skeleton (`core`, `database`, `models`, `schemas`, `services`, `api/v1`)
  - [x] Install initial CPU-first backend dependencies in `backend/.venv`
  - [x] Implement `GET /api/v1/health` endpoint
  - [x] Implement video upload, listing, metadata retrieval/update, deletion, and RFC 7233 byte-range streaming
  - [x] Create React + TypeScript + Vite + Tailwind frontend skeleton and HTML5 video player
- [x] **Milestone 2 — Video Intelligence Foundation:**
  - [x] Install portable FFmpeg/FFprobe `9.1-essentials_build` at `E:\tools\ffmpeg\` and Milestone 2 CV packages (`ffmpeg-python`, `opencv-python`, `numpy`, `pillow`)
  - [x] Implement `backend/app/video_processing/ffmpeg_service.py` (duration/FPS/resolution/codec probing, JPEG thumbnail generation, timestamped frame extraction preserving `pts_time`)
  - [x] Add `ExtractedFrame` and `SurgicalEvent` ORM models (`backend/app/models/event.py`), schemas, processing service, and APIs (`POST /process`, `GET /thumbnail`, `GET /frames`, `GET /frames/{id}/image`, `GET/POST/DELETE /events`)
  - [x] Build `frontend/src/timeline/SurgicalTimeline.tsx` (interactive timeline scrubber, extracted frame strip, timestamped study notes, structured event log) and thumbnail library cards
  - [x] Verify Milestone 2 end-to-end with `pytest` (`4 passed`) and `vite build`

## Current Tasks

- [ ] **Milestone 3 — Surgical Phase Recognition (Next):**
  - [ ] Inspect CAMMA `Surgical-Phase-Recognition` and `SurgFormer` repositories (README, requirements, licenses, weights, CPU/Windows compatibility)
  - [ ] Document dataset access status and establish a clean model-independent phase inference adapter interface (`backend/app/phase_recognition/`)
  - [ ] Support phase timeline visualization and confidence/uncertainty display when a validated compatible model is configured

## Pending Tasks (Milestones 4–7)

- [ ] **Milestone 4:** Set up PostgreSQL + pgvector (`docker-compose.yml`), build cited medical knowledge ingestion & RAG, implement structured surgical instructor explanations and pluggable offline TTS narration
- [ ] **Milestone 5:** Build normalized-coordinate visual annotation engine (arrows, labels, boxes, outlines, zoom panels) synchronized with narration
- [ ] **Milestone 6:** Experimental live webcam/simulator capture decoupled from inference pipeline + optional ArUco tracking
- [ ] **Milestone 7:** End-to-end testing, timestamp accuracy validation, offline verification, educator review workflow, v0.1 release prep

## Blocked Tasks

- *None* (Note: Milestone 4 full `pgvector` RAG requires PostgreSQL + pgvector via Docker or native Windows Postgres).

## Future Improvements (Post-v0.1)

- Three.js / React Three Fiber interactive 3D anatomy viewer
- Learning analytics dashboard with Recharts
- Google Colab / Kaggle training notebooks for MS-TCN / SurgFormer baselines
