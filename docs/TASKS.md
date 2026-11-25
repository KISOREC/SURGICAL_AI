# Tasks — Surgical AI v0.1

## Completed Tasks

- [x] Inspect host hardware, OS, Python, Node.js, Git, GPU, and disk space
- [x] Initialize Git repository and modular directory tree
- [x] Create mandatory documentation and AI handoff files
- [x] **Milestone 1 — Foundation:** FastAPI backend, video upload/list/metadata/delete, HTTP `206` Range streaming, React + Vite + Tailwind frontend + HTML5 player
- [x] **Milestone 2 — Video Intelligence Foundation:** Portable FFmpeg/FFprobe (`E:\tools\ffmpeg\`), probing, thumbnails, timestamped frame extraction (`pts_time`), `SurgicalEvent` storage, `SurgicalTimeline` UI
- [x] **Milestone 3 — Surgical Phase Recognition:** Upstream repo/dataset audit, CPU PyTorch `2.15.0+cpu`, `MobileNetV3-Small + MS-TCN` adapter (`checkpoint_required` guard), verified phase import, `PhaseAnalysisPanel` UI
- [x] **Milestone 4 — AI Surgical Instructor:** `KnowledgeChunk` (`pgvector` + SQLite JSON), cited medical knowledge base, RAG search/ingestion/review, Ollama/template LLM adapter, 4-stage lesson builder, offline Windows SAPI5 TTS (`pyttsx3`), timestamped Q&A, self-check MCQs
- [x] **Milestone 5 — Intelligent Highlighting:** `VideoAnnotation` normalized `[0..1]` engine, independent SVG/Canvas overlay renderer, live `<canvas>` zoom magnifier, spotlight dimming, non-spatial uncertainty callouts, click-to-annotate studio
- [x] **Milestone 5.1 — Reliability, Evidence Validation & Educational Quality Audit:**
  - [x] Diagnosed and resolved missing extracted frame thumbnails (re-indexed into `E:\Surgical-AI\storage\frames\`), added `Cache-Control: no-cache` on thumbnails, and added `onError` image fallbacks in `SurgicalTimeline` and `LibraryPage`
  - [x] Replaced `"Visually Observed"` Q&A label with explicit 4-part evidence separation (`frame_extracted`, `frame_inspected`, `ai_predictions`, `educator_verified`) plus out-of-scope uncertainty refusal
  - [x] Separated `curriculum_guided` (non-timestamped 7 stages) from `video_grounded` segments (eliminating fake evenly-spaced video timestamps)
  - [x] Audited 7-stage curriculum content & clarified Hepatocystic vs. Calot's original triangle anatomy in `seed_data.py` (with automatic seed refresh in `ensure_seed_knowledge`)
  - [x] Expanded assessments to 7 MCQs with live scoring and `localStorage` persistence across page reloads
  - [x] Replaced stale `"Milestone 2"` ingestion wording, added explicit event-count breakdown (`1 ingestion, 60 samples`), and verified audio/TTS failure retention
  - [x] Verified with `pytest` (`8 passed`), `vite build`, live integration script on 2:38 video + new synthetic clip, and real browser DOM verification

- [x] **Milestone 6 — Live Simulation:**
  - [x] Build experimental webcam / laparoscopic simulator capture page (`frontend/src/pages/LiveSimulationPage.tsx`) keeping display smooth and independent from inference pipeline, with `MediaDevices` permission/selection/disconnect states and `MediaRecorder` replay handoff
  - [x] Implement low-rate frame sampling (1–3 FPS default, 5 FPS max) + bounded backpressure (`drop_when_busy_keep_latest`) + backend simulation session & frame analysis APIs (`backend/app/surgical_vision/`), optional 2D OpenCV ArUco marker tracking (`DICT_4X4_50`), and honest instrument-model status (`checkpoint_required` when no weights exist)
  - [x] Implement live Curriculum-Guided instructor panel (`frontend/src/simulation/SimulationInstructorPanel.tsx`) with 4-part evidence distinctions, study notes, Q&A, Web Speech narration controls, and documented ArUco calibration guide (`docs/SIMULATION_ARUCO_GUIDE.md`)

## Pending Tasks (Milestone 7)

- [ ] **Milestone 7:** End-to-end testing, timestamp accuracy validation, offline verification, educator review workflow, v0.1 release prep

## Blocked Tasks

- *None*

## Future Improvements (Post-v0.1)

- Three.js / React Three Fiber interactive 3D anatomy viewer
- Learning analytics dashboard with Recharts
- Train Cholec80 MS-TCN / CholecT50 instrument models on Colab/Kaggle GPU
