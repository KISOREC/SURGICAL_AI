# Tasks — Surgical AI v0.1

## Completed Tasks

- [x] Inspect host hardware, OS, Python, Node.js, Git, GPU, and disk space
- [x] Initialize Git repository and modular directory tree
- [x] Create mandatory documentation and AI handoff files
- [x] **Milestone 1 — Foundation:**
  - [x] FastAPI backend (`health`, video upload, list, metadata, delete, HTTP `206` Range streaming)
  - [x] React + TypeScript + Vite + Tailwind frontend, upload card, library, and HTML5 player
- [x] **Milestone 2 — Video Intelligence Foundation:**
  - [x] Portable FFmpeg/FFprobe `9.1-essentials_build` at `E:\tools\ffmpeg\` + CV packages
  - [x] Video probing, thumbnail generation, timestamped frame extraction (`pts_time`), `SurgicalEvent` storage, and `SurgicalTimeline` UI
- [x] **Milestone 3 — Surgical Phase Recognition:**
  - [x] Upstream repo & dataset audit (`RESEARCH_REFERENCES.md`, `DATASETS.md`, `datasets/registry/datasets.json`)
  - [x] CPU PyTorch (`2.15.0+cpu`) + `MobileNetV3-Small + MS-TCN` adapter, honest `checkpoint_required` guard, verified phase import, and `PhaseAnalysisPanel` UI
- [x] **Milestone 4 — AI Surgical Instructor:**
  - [x] Installed `pyttsx3==2.99` (`pywin32`, `comtypes`) and verified offline Windows SAPI5 WAV synthesis
  - [x] Built `KnowledgeChunk` (`pgvector` + SQLite JSON vector fallback), seeded 13 cited open-educational medical chunks, semantic RAG search, custom ingestion, and educator review workflow
  - [x] Implemented `OllamaLLMAdapter` + `GroundedTemplateAdapter` fallback, structured lesson builder (`before_video` w/ general PPE checklist, `during_video`, `after_phase` recap, `end_summary`), self-check quiz generator, and timestamped Q&A enforcing observed / predicted / knowledge / uncertain separation
  - [x] Implemented `NarrationPlayerPanel` (synchronized audio, speed `0.75x`–`1.5x`, subtitles, clickable transcript), `StudentQAPanel`, and `SelfCheckQuizPanel`
  - [x] Verified with `pytest` (`6 passed`) and `vite build`

## Current Tasks

- [ ] **Milestone 5 — Intelligent Highlighting (Next):**
  - [ ] Implement normalized-coordinate `Annotation` model, schemas, and APIs (`backend/app/annotations/`) driven strictly by verified metadata or CV detections (never LLM-invented coordinates)
  - [ ] Build `frontend/src/annotation-engine/` Canvas/SVG overlay renderer supporting arrows, labels, bounding boxes, highlight outlines, optional dimming, and zoomed-in explanatory crop panels synchronized with video playback and narration
  - [ ] Add uncertainty fallback text callout panel when visual localization is unavailable

## Pending Tasks (Milestones 6–7)

- [ ] **Milestone 6:** Experimental live webcam/simulator capture decoupled from inference pipeline + optional ArUco tracking
- [ ] **Milestone 7:** End-to-end testing, timestamp accuracy validation, offline verification, educator review workflow, v0.1 release prep

## Blocked Tasks

- *None*

## Future Improvements (Post-v0.1)

- Three.js / React Three Fiber interactive 3D anatomy viewer
- Learning analytics dashboard with Recharts
- Train Cholec80 MS-TCN weights in Colab/Kaggle GPU and export to `models/phase/`
- Optional `faster-whisper` audio transcription for narrated surgical video imports
