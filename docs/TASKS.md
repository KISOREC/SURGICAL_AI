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
  - [x] Inspected `CAMMA-public/Surgical-Phase-Recognition`, `xmed-lab/SurgFormer`, `CAMMA-public/TF-Cholec80`, `CAMMA-public/cholect50`, and `parsa-pourmand/surgical-tool-tracking`; updated `docs/RESEARCH_REFERENCES.md`, `docs/DATASETS.md`, and `datasets/registry/datasets.json`
  - [x] Installed CPU-only `torch==2.15.0+cpu` and `torchvision==0.29.2+cpu`
  - [x] Implemented Cholec80 7-phase taxonomy (`taxonomy.py`), `MobileNetV3-Small + MS-TCN` CPU baseline (`mstcn.py`), model-independent `PhaseRecognitionAdapter` (`base.py`, `mstcn_adapter.py`), and Colab/Kaggle training template (`research/phase_recognition/train_mstcn_cholec80.py`)
  - [x] Added `/api/v1/phases/models`, `/api/v1/videos/{id}/analyze-phases` (honest `checkpoint_required` guard when weights are absent), and `/api/v1/videos/{id}/phases/import` (verified educator/dataset phase annotations)
  - [x] Built `frontend/src/timeline/PhaseAnalysisPanel.tsx` (color-coded phase bar, active phase summary, confidence/uncertainty flags, verified annotation importer)
  - [x] Verified with `pytest` (`5 passed`) and `vite build`

## Current Tasks

- [ ] **Milestone 4 — AI Surgical Instructor (Next):**
  - [ ] Set up PostgreSQL + pgvector (or evaluate local/Docker Postgres vs local vector store fallback) and build medical knowledge schema + cited ingestion pipeline
  - [ ] Implement structured AI Surgical Instructor workflow (pre-lesson intro, during-video context-aware explanations with uncertainty handling, post-phase recap, end-of-lesson summary + self-check questions)
  - [ ] Implement model-independent LLM adapter (Ollama optional local inference + deterministic evidence-grounded fallback when Ollama is offline)
  - [ ] Implement pluggable offline TTS narration service (Windows-compatible offline speech synthesis) and frontend synchronized narration + Q&A panel (`frontend/src/narration/`, `frontend/src/ai-tutor/`, `frontend/src/assessments/`)

## Pending Tasks (Milestones 5–7)

- [ ] **Milestone 5:** Build normalized-coordinate visual annotation engine (arrows, labels, boxes, outlines, zoom panels) synchronized with narration
- [ ] **Milestone 6:** Experimental live webcam/simulator capture decoupled from inference pipeline + optional ArUco tracking
- [ ] **Milestone 7:** End-to-end testing, timestamp accuracy validation, offline verification, educator review workflow, v0.1 release prep

## Blocked Tasks

- *None* (Note: Cholec80 85.2 GB full download requires Colab/Kaggle due to laptop disk size; Milestone 4 `pgvector` requires PostgreSQL + pgvector if Docker/Postgres is installed).

## Future Improvements (Post-v0.1)

- Three.js / React Three Fiber interactive 3D anatomy viewer
- Learning analytics dashboard with Recharts
- Train Cholec80 MS-TCN weights in Colab/Kaggle GPU and export to `models/phase/`
