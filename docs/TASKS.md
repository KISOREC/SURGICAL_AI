# Tasks — Surgical AI v0.1

## Completed Tasks

- [x] Inspect host hardware, OS, Python, Node.js, Git, GPU, and disk space
- [x] Initialize Git repository and modular directory tree
- [x] Create mandatory documentation and AI handoff files
- [x] **Milestone 1 — Foundation:** FastAPI backend, video upload/list/metadata/delete, HTTP `206` Range streaming, React + Vite + Tailwind frontend + HTML5 player
- [x] **Milestone 2 — Video Intelligence Foundation:** Portable FFmpeg/FFprobe (`E:\tools\ffmpeg\`), probing, thumbnails, timestamped frame extraction (`pts_time`), `SurgicalEvent` storage, `SurgicalTimeline` UI
- [x] **Milestone 3 — Surgical Phase Recognition:** Upstream repo/dataset audit, CPU PyTorch `2.15.0+cpu`, `MobileNetV3-Small + MS-TCN` adapter (`checkpoint_required` guard), verified phase import, `PhaseAnalysisPanel` UI
- [x] **Milestone 4 — AI Surgical Instructor:** `KnowledgeChunk` (`pgvector` + SQLite JSON), 13 seeded cited chunks, RAG search/ingestion/review, Ollama/template LLM adapter, 4-stage lesson builder, offline Windows SAPI5 TTS (`pyttsx3`), timestamped Q&A, self-check MCQs
- [x] **Milestone 5 — Intelligent Highlighting:**
  - [x] Implemented `VideoAnnotation` ORM model, strict Pydantic validation (normalized `[0..1]` coordinates, verified/CV source enforcement, non-spatial `callout` uncertainty fallback), and `/api/v1/videos/{id}/annotations*` endpoints
  - [x] Built independent `AnnotationOverlayRenderer` (SVG arrows, bounding boxes, polygon outlines, text labels, spotlight background dimming mask, non-spatial callout cards) and `ZoomMagnifierPanel` (live `<canvas>` region magnification)
  - [x] Built `AnnotationStudioPanel` (overlay/dimming/zoom toggles, phase callout sync, interactive click/drag coordinate capture on video, timestamped annotation list)
  - [x] Verified with `pytest` (`7 passed`) and `vite build`

## Current Tasks

- [ ] **Milestone 6 — Live Simulation (Next):**
  - [ ] Build experimental webcam / laparoscopic simulator capture page (`frontend/src/pages/LiveSimulationPage.tsx`) keeping display smooth and independent from inference pipeline
  - [ ] Implement low-rate frame sampling (2–5 FPS) + backend simulation session & frame analysis APIs (`backend/app/surgical_vision/`), optional OpenCV ArUco marker tracking, and honest instrument-model status (`checkpoint_required` when no YOLO weights exist, never claiming clinical competency)
  - [ ] Store simulation session events in the shared `SurgicalEvent` format

## Pending Tasks (Milestone 7)

- [ ] **Milestone 7:** End-to-end testing, timestamp accuracy validation, offline verification, educator review workflow, documentation polish, v0.1 release prep

## Blocked Tasks

- *None*

## Future Improvements (Post-v0.1)

- Three.js / React Three Fiber interactive 3D anatomy viewer
- Learning analytics dashboard with Recharts
- Train Cholec80 MS-TCN / CholecT50 instrument models on Colab/Kaggle GPU
