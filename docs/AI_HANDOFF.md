# AI Handoff — Persistent Project Memory

> **RULE:** Every AI coding agent MUST read this file before modifying code, and MUST update it after every meaningful task or before context ends.

## 1. Project Objective

Build **Surgical AI v0.1**, a local-first, open-source, CPU-compatible AI-powered surgical education and video understanding platform for MBBS students, medical educators, and simulation trainees. It transforms recorded surgical procedures and simulation videos into structured, narrated, visually annotated, evidence-grounded lessons. Strictly educational; never clinical navigation.

## 2. Current Development Stage

- **Active Milestone:** Milestone 3 — Surgical Phase Recognition (**COMPLETED**)
- **Next Milestone:** Milestone 4 — AI Surgical Instructor (RAG + Explanations + Offline TTS)

## 3. Completed Features

- **Milestone 1 — Foundation:** Modular repo structure, Git, FastAPI backend (`health`, video upload/list/metadata/delete, HTTP `206` Range streaming), React + Vite + Tailwind frontend + HTML5 player.
- **Milestone 2 — Video Intelligence Foundation:** Portable FFmpeg/FFprobe `9.1-essentials_build` (`E:\tools\ffmpeg\`), video probing, thumbnails, timestamped frame extraction (`pts_time`), `ExtractedFrame` & `SurgicalEvent` ORM storage, and `SurgicalTimeline` UI.
- **Milestone 3 — Surgical Phase Recognition:**
  - Upstream repo & dataset audit (`CAMMA Surgical-Phase-Recognition`, `SurgFormer`, `TF-Cholec80`, `cholect50`, `surgical-tool-tracking`) recorded in `docs/RESEARCH_REFERENCES.md`, `docs/DATASETS.md`, and `datasets/registry/datasets.json`.
  - CPU-only PyTorch (`2.15.0+cpu`) + TorchVision (`0.29.2+cpu`) installed in `backend/.venv`.
  - Cholec80 7-phase taxonomy (`backend/app/phase_recognition/taxonomy.py`), pure-PyTorch `MobileNetV3-Small + MS-TCN` temporal baseline (`mstcn.py`), model-independent `PhaseRecognitionAdapter` (`base.py`, `mstcn_adapter.py`), and Colab/Kaggle training template (`research/phase_recognition/train_mstcn_cholec80.py`).
  - Phase APIs (`GET /api/v1/phases/models`, `POST /api/v1/videos/{id}/analyze-phases`, `POST /api/v1/videos/{id}/phases/import`) and `PhaseAnalysisPanel` UI with proportional color-coded phase bar, confidence/uncertainty flags, and honest `checkpoint_required` guard when `models/phase/` has no checkpoint.

## 4. Incomplete Features

- **Milestone 4:** PostgreSQL + pgvector setup (or local vector store fallback), cited medical knowledge ingestion & RAG, AI surgical instructor workflow, offline TTS narration.
- **Milestone 5:** Normalized-coordinate visual annotation renderer (arrows, labels, boxes, zoom panels).
- **Milestone 6:** Experimental live webcam/simulator capture + optional ArUco tracking.
- **Milestone 7:** End-to-end validation, offline checks, educator review workflow, v0.1 release.

## 5. Exact Files Created

- Milestones 1–2: See `docs/CHANGELOG.md`.
- Milestone 3:
  - `datasets/registry/datasets.json`
  - `research/phase_recognition/train_mstcn_cholec80.py`
  - `backend/app/phase_recognition/taxonomy.py`
  - `backend/app/phase_recognition/mstcn.py`
  - `backend/app/phase_recognition/base.py`
  - `backend/app/phase_recognition/mstcn_adapter.py`
  - `backend/app/schemas/phase.py`
  - `backend/app/services/phase_service.py`
  - `backend/app/api/v1/phases.py`
  - `frontend/src/timeline/PhaseAnalysisPanel.tsx`

## 6. Exact Files Modified

- Milestone 3: `backend/requirements.txt`, `backend/app/core/config.py`, `backend/app/api/v1/router.py`, `backend/tests/test_api.py`, `frontend/src/types/video.ts`, `frontend/src/lib/api.ts`, `frontend/src/pages/LessonWorkspacePage.tsx`, `docs/*`.

## 7. Architecture Decisions

- **Pure-PyTorch CPU MS-TCN baseline (`DEC-006`):** Replaced legacy TF 1.14 (CAMMA) and CUDA-operator-bound `SurgFormer` with a CPU-compatible `MobileNetV3-Small + MS-TCN` adapter (`MSTCNCheckpointAdapter`) behind `PhaseRecognitionAdapter`.
- **Zero fabricated predictions:** When `models/phase/manifest.json` + `.pt` weights are absent, `/analyze-phases` reports `checkpoint_required` and emits 0 synthetic predictions. Educators/students can import verified phase annotations via `/phases/import` (`verification_status="verified_annotation"`).
- **Disk hygiene:** Temp directory redirected to `E:` during PyTorch install (`C:` ~3.75 GB free; `E:` ~69.9 GB free).

## 8. Installed Dependencies

- Backend venv: `E:\Surgical-AI\backend\.venv`
- Frontend packages: `E:\Surgical-AI\frontend\node_modules`
- External binary: `E:\tools\ffmpeg\ffmpeg.exe` & `ffprobe.exe`

## 9. Dependency Versions

See [docs/DEPENDENCIES.md](DEPENDENCIES.md) (notable Milestone 3 additions: `torch==2.15.0+cpu`, `torchvision==0.29.2+cpu`).

## 10. Commands That Successfully Worked

- `E:\Surgical-AI\backend\.venv\Scripts\python.exe -m pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch torchvision`
- `E:\Surgical-AI\backend\.venv\Scripts\python.exe -m pytest E:\Surgical-AI\backend\tests -v` (`5 passed in 19.42s`, run with `BypassSandbox: true`)
- `npm --prefix E:\Surgical-AI\frontend run build` (`tsc -b && vite build`, built in 8.13s)

## 11. Commands That Failed

- `docker --version`, `nvidia-smi`, `psql`, `ollama` — not installed / not on `PATH`.
- Running `pytest` inside restricted sandbox hangs in Python `asyncio` `socket._fallback_socketpair`; running with `BypassSandbox: true` passes cleanly.

## 12. Current Application Startup Procedure

1. Backend: `cd E:\Surgical-AI\backend && .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000`
2. Frontend: `cd E:\Surgical-AI\frontend && npm run dev`
3. Open `http://127.0.0.1:5173`.

## 13. Database Configuration

- Active local dev: `sqlite+aiosqlite:///E:/Surgical-AI/storage/surgical_ai.db`
- Future Postgres + pgvector target: `docker-compose.yml` (`pgvector/pgvector:pg16`).

## 14. Model Installation Status

- **Phase recognition:** Adapter (`mstcn_mobilenetv3_cpu`) ready for checkpoints; no pre-trained weights bundled yet (`status: checkpoint_required`).
- **Instrument detection:** Not installed (Milestone 5/6).
- **Embeddings / LLM / TTS:** Not installed (Milestone 4).

## 15. Dataset Access Status

- `Cholec80` (~85.2 GB extracted, 166 GB needed for extraction — use Colab/Kaggle only), `CholecT50` (`CC BY-NC-SA 4.0`), `TMVP-SurVideo`, `EgoSurgery` documented in `docs/DATASETS.md` and `datasets/registry/datasets.json`. None downloaded locally.

## 16. Model Checkpoints and Locations

- Expected location for phase recognition: `E:\Surgical-AI\models\phase\manifest.json` + `.pt` weights (currently empty).

## 17. Known Bugs

- See `docs/KNOWN_ISSUES.md`.

## 18. Outstanding Tasks

- Milestone 4 through Milestone 7 (see `docs/TASKS.md`).

## 19. Next Recommended Action

Begin **Milestone 4 — AI Surgical Instructor**:
1. Implement medical knowledge schema + cited knowledge ingestion (`backend/app/medical_knowledge/`) supporting PostgreSQL `pgvector` and a clean local SQLite/numpy cosine-similarity fallback when Docker/Postgres is not running.
2. Seed legally open/original educational surgical anatomy & laparoscopic cholecystectomy reference material with explicit citations and license tags.
3. Build structured AI Surgical Instructor service (`pre-lesson intro`, `during-video context-aware explanations` distinguishing visual observation / prediction / medical knowledge / uncertainty, `phase summary`, `end-of-lesson summary + Q&A`) with pluggable LLM adapter (Ollama optional + deterministic retrieval-grounded fallback).
4. Build pluggable offline TTS narration service (`backend/app/narration/`) + frontend synchronized narration & AI Tutor/Q&A UI.

## 20. Current Git Branch and Latest Commit

- Branch: `master`
- Latest commits:
  - Milestone 3 commit pending right after this doc update
  - `fecf49a` — `docs: record Milestone 2 commit hash in AI_HANDOFF.md`
  - `27e836f` — `feat(milestone-2): add FFmpeg video processing, frame extraction, and event timeline`
  - `ba6b040` — `feat(milestone-1): initialize Surgical AI foundation, video upload, and playback`

## 21. Important Research References

- See `docs/RESEARCH_REFERENCES.md`.

## 22. Security and Licensing Concerns

- Respect `CC BY-NC-SA 4.0` on CAMMA repositories and Cholec80/CholecT50; do not copy code from `parsa-pourmand/surgical-tool-tracking` (no license); review Ultralytics AGPL-3.0 before any future integration.

---

## Mandatory Continuation Prompt

"Continue development of Surgical AI from the existing project state.

First inspect README.md, docs/AI_HANDOFF.md, docs/CHANGELOG.md, docs/TASKS.md, docs/ARCHITECTURE.md and docs/KNOWN_ISSUES.md.

Inspect the actual source code and Git status.

Do not assume previous work is complete merely because it is described in documentation.

Verify the current implementation, identify the last completed task, inspect outstanding errors and continue from the documented next step.

Do not unnecessarily rewrite working components.

Preserve the established architecture and existing functionality.

Update all project documentation after every meaningful change.

Run relevant tests before reporting completion.

Never fabricate test results, completed features or model capabilities."
