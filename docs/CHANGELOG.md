# Changelog — Surgical AI

All meaningful code, dependency, and documentation modifications are recorded here.

---

## [0.1.0-ux-fix] — Storage Path Fix, Auto-FFmpeg Processing, and Full Curriculum + Whisper Narration

Date: 2026-11-26
Version: 0.1.0
Feature: Fixed `STORAGE_ROOT` path resolution, auto-processing on upload, video thumbnail poster, continuous 7-stage curriculum narration + optional `faster-whisper` audio grounding
Files created:
- `backend/app/narration/transcriber.py`
Files modified:
- `.env.example`, `backend/requirements.txt`, `backend/app/core/config.py`, `backend/app/api/v1/videos.py`, `backend/app/services/instructor_service.py`
- `frontend/src/video-player/SurgicalVideoPlayer.tsx`, `frontend/src/narration/NarrationPlayerPanel.tsx`
- `docs/DEPENDENCIES.md`, `docs/CHANGELOG.md`, `docs/AI_HANDOFF.md`
Changes made:
- Fixed `STORAGE_ROOT=../storage` resolving outside `E:\Surgical-AI` to `E:\storage`; normalized relative paths to `E:\Surgical-AI\storage`.
- Enabled automatic FFmpeg metadata probing, thumbnail generation, and timestamped frame extraction during upload.
- Added optional `faster-whisper` (`tiny`, CPU `int8`) audio-track transcription (`transcriber.py`) and upgraded `instructor_service.py` to deliver a full 7-stage curriculum-guided lesson (explicitly labeled as curriculum-guided when no CV phase checkpoint is installed) rather than a single placeholder message.
- Added `<video poster={thumbnail_url}>` and continuous auto-advance narration playback in `NarrationPlayerPanel.tsx`.
Dependencies added or removed:
- Added `faster-whisper==1.2.1` (+ `ctranslate2==4.9.1`, `onnxruntime==1.32.0`, `av==19.0.2`, `huggingface-hub==2.4.0`, `tokenizers==0.23.3`).
Reason for modification: User inspection feedback showed initial black video frame before play, `../storage` writing outside project root, and single generic narration segment when no CV checkpoint was installed.
Testing performed:
- `E:\Surgical-AI\backend\.venv\Scripts\python.exe -m pytest E:\Surgical-AI\backend\tests -v`
- `npm --prefix E:\Surgical-AI\frontend run build`
Test results:
- `pytest`: 7 passed in 18.39s.
- `npm run build`: `tsc -b && vite build` succeeded in 6.74s.
Known issues: None.

---

## [0.1.0-milestone5] — Milestone 5: Intelligent Highlighting

Date: 2026-11-26
Version: 0.1.0
Feature: Milestone 5 Intelligent Highlighting (Normalized Visual Annotation Engine, Spotlight Dimming, Live Canvas Zoom Panel, Uncertainty Callouts, Click-to-Annotate Studio)
Files created:
- `backend/app/models/annotation.py`
- `backend/app/schemas/annotation.py`
- `backend/app/annotations/service.py`
- `backend/app/api/v1/annotations.py`
- `frontend/src/annotation-engine/AnnotationOverlayRenderer.tsx`
- `frontend/src/annotation-engine/ZoomMagnifierPanel.tsx`
- `frontend/src/annotation-engine/AnnotationStudioPanel.tsx`
Files modified:
- `backend/app/models/video.py`, `backend/app/database/session.py`, `backend/app/api/v1/router.py`, `backend/tests/test_api.py`
- `frontend/src/types/video.ts`, `frontend/src/lib/api.ts`, `frontend/src/video-player/SurgicalVideoPlayer.tsx`, `frontend/src/pages/LessonWorkspacePage.tsx`
- `docs/TASKS.md`, `docs/CHANGELOG.md`, `docs/AI_HANDOFF.md`
Changes made:
- Added `VideoAnnotation` ORM model and strict Pydantic coordinate/source validation (`[0..1]` bounds; spatial types require target coordinates; `callout` handles missing localization without drawing misleading arrows; allowed sources restricted to `cv_detection`, `segmentation`, `verified_annotation`, `educator_callout`).
- Added `/api/v1/videos/{id}/annotations` CRUD, batch `/import`, and `/sync-callouts` endpoints.
- Built independent SVG/Canvas overlay renderer with arrows, boxes, polygon outlines, labels, SVG `<mask>` spotlight dimming, live `<canvas>` region magnifier (`ZoomMagnifierPanel`), uncertainty callout cards, and interactive click/drag coordinate capture on the video player.
Dependencies added or removed: None.
Reason for modification: Complete Milestone 5 deliverable (visually annotated surgical lessons synchronized with video timestamps).
Testing performed:
- `E:\Surgical-AI\backend\.venv\Scripts\python.exe -m pytest E:\Surgical-AI\backend\tests -v`
- `npm --prefix E:\Surgical-AI\frontend run build`
Test results:
- `pytest`: 7 passed in 20.66s (`test_visual_annotations_validation_and_sync_callouts` verified coordinate/target validation rejections, normalized arrow + zoom_panel creation, uncertainty callout sync, and deletion).
- `npm run build`: `tsc -b && vite build` succeeded in 6.38s (`dist/assets/index-DgV4ogjm.js`, `364.64 kB`).
Known issues: None.

---

## [0.1.0-milestone4] — Milestone 4: AI Surgical Instructor

Date: 2026-11-26
Version: 0.1.0
Feature: Milestone 4 AI Surgical Instructor (Cited Medical Knowledge RAG, Structured Lesson Builder, Offline Windows SAPI5 TTS, Timestamped Q&A, Self-Check Quiz)
Files created:
- `backend/app/models/knowledge.py`
- `backend/app/models/narration.py`
- `backend/app/medical_knowledge/embeddings.py`
- `backend/app/medical_knowledge/seed_data.py`
- `backend/app/medical_knowledge/retriever.py`
- `backend/app/narration/tts_engine.py`
- `backend/app/services/llm_adapter.py`
- `backend/app/assessments/quiz_service.py`
- `backend/app/schemas/instructor.py`
- `backend/app/services/instructor_service.py`
- `backend/app/api/v1/knowledge.py`
- `backend/app/api/v1/instructor.py`
- `frontend/src/narration/NarrationPlayerPanel.tsx`
- `frontend/src/ai-tutor/StudentQAPanel.tsx`
- `frontend/src/assessments/SelfCheckQuizPanel.tsx`
Files modified:
- `backend/requirements.txt`, `backend/app/core/config.py`, `backend/app/database/session.py`, `backend/app/models/video.py`, `backend/app/services/video_service.py`, `backend/app/api/v1/router.py`, `backend/tests/test_api.py`
- `frontend/src/types/video.ts`, `frontend/src/lib/api.ts`, `frontend/src/pages/LessonWorkspacePage.tsx`
- `docs/DEPENDENCIES.md`, `docs/DECISIONS.md`, `docs/TASKS.md`, `docs/CHANGELOG.md`, `docs/AI_HANDOFF.md`
Changes made:
- Installed `pyttsx3==2.99` (`comtypes==1.5.0`, `pywin32==312`) and implemented thread-safe Windows SAPI5 offline WAV synthesis (`WindowsSAPITTSAdapter` behind `TTSAdapter`).
- Added `KnowledgeChunk` (`pgvector` `Vector(384)` on Postgres + `JSON` cosine fallback on SQLite), seeded 13 cited educational chunks (WHO, SAGES, OpenStax CC BY 4.0, Cholec80 taxonomy), and added knowledge search, ingestion, and educator review endpoints (`/api/v1/knowledge*`).
- Added `OllamaLLMAdapter` with deterministic `GroundedTemplateAdapter` fallback, generating `before_video` (with non-institution-specific PPE checklist), `during_video`, `after_phase` recap, and `end_summary` segments plus self-check MCQs.
- Added `/api/v1/videos/{id}/lesson/generate`, `/lesson`, `/narration/{seg_id}/audio`, and `/ask` (distinguishing visually observed, AI predictions, established medical knowledge, and uncertain/unverified information).
- Built frontend `NarrationPlayerPanel`, `StudentQAPanel`, and `SelfCheckQuizPanel` integrated into `LessonWorkspacePage`.
Dependencies added or removed:
- Added `pyttsx3==2.99`, `comtypes==1.5.0`, `pypiwin32==223`, `pywin32==312`.
Reason for modification: Complete Milestone 4 deliverable (narrated, evidence-grounded surgical learning experience).
Testing performed:
- `E:\Surgical-AI\backend\.venv\Scripts\python.exe -m pytest E:\Surgical-AI\backend\tests -v`
- `npm --prefix E:\Surgical-AI\frontend run build`
Test results:
- `pytest`: 6 passed in 28.51s (including cited knowledge seeding & search, educator review status, lesson generation across all 4 stage types, real offline WAV TTS RIFF audio streaming, 4-part epistemic Q&A, and narration cleanup).
- `npm run build`: `tsc -b && vite build` succeeded in 6.88s (`dist/assets/index-ClX7A8sX.js`, `348.55 kB`).
Known issues:
- Ollama is not installed locally, so lesson generation uses `GroundedTemplateAdapter` by default until Ollama (`qwen2.5:3b-instruct`) is installed.

---

## [0.1.0-milestone3] — Milestone 3: Surgical Phase Recognition

Date: 2026-11-26
Version: 0.1.0
Feature: Milestone 3 Surgical Phase Recognition (Research repo audit, CPU PyTorch MS-TCN baseline, model-independent phase adapter, phase timeline UI)
Files created:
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
Files modified:
- `backend/requirements.txt`, `backend/app/core/config.py`, `backend/app/api/v1/router.py`, `backend/tests/test_api.py`
- `frontend/src/types/video.ts`, `frontend/src/lib/api.ts`, `frontend/src/pages/LessonWorkspacePage.tsx`
- `docs/RESEARCH_REFERENCES.md`, `docs/DATASETS.md`, `docs/DEPENDENCIES.md`, `docs/DECISIONS.md`, `docs/TASKS.md`, `docs/CHANGELOG.md`, `docs/AI_HANDOFF.md`
Changes made:
- Inspected upstream GitHub repos (`CAMMA-public/Surgical-Phase-Recognition`, `xmed-lab/SurgFormer`, `CAMMA-public/TF-Cholec80`, `CAMMA-public/cholect50`, `parsa-pourmand/surgical-tool-tracking`) and documented licenses, dependencies, weight status, and hardware/OS compatibility.
- Installed CPU-only `torch==2.15.0+cpu` and `torchvision==0.29.2+cpu` inside `backend/.venv`.
- Implemented Cholec80 7-phase taxonomy, `MSTCNPhasePipeline` (`MobileNetV3-Small + MS-TCN`), and `PhaseRecognitionAdapter` interface returning `checkpoint_required` when no validated weights exist in `models/phase/` (never fabricating predictions) and running CPU inference when a `manifest.json` + `.pt` checkpoint is present.
- Added `/api/v1/phases/models`, `/api/v1/videos/{id}/analyze-phases`, and `/api/v1/videos/{id}/phases/import` (verified human/dataset annotations), plus the interactive `PhaseAnalysisPanel` UI with proportional color-coded phase bar, confidence/uncertainty flags, and click-to-seek.
Dependencies added or removed:
- Added `torch==2.15.0+cpu`, `torchvision==0.29.2+cpu` (and transitive deps: `filelock`, `fsspec`, `jinja2`, `mpmath`, `networkx`, `setuptools`, `sympy`).
Reason for modification: Complete Milestone 3 deliverable (educational surgical phase timeline and model-independent inference architecture).
Testing performed:
- `E:\Surgical-AI\backend\.venv\Scripts\python.exe -m pytest E:\Surgical-AI\backend\tests -v`
- `npm --prefix E:\Surgical-AI\frontend run build`
Test results:
- `pytest`: 5 passed in 19.42s (verified `checkpoint_required` guard, verified annotation import + Cholec80 label normalization, and end-to-end CPU `MSTCNPhasePipeline` forward pass over FFmpeg-extracted frames measuring real CPU latency).
- `npm run build`: `tsc -b && vite build` succeeded in 8.13s (`dist/assets/index-5WQeqAc_.js`, `335.40 kB`).
Known issues:
- No pretrained Cholec80 phase weights are bundled in `models/phase/` yet (`status: checkpoint_required`); Colab/Kaggle GPU training is required to produce `mstcn_cholec80.pt`.

---

## [0.1.0-milestone2] — Milestone 2: Video Intelligence Foundation

Date: 2026-11-25
Version: 0.1.0
Feature: Milestone 2 Video Intelligence Foundation (FFmpeg probing, thumbnail generation, timestamped frame extraction, structured event timeline)
Files created:
- `backend/app/models/event.py`
- `backend/app/schemas/event.py`
- `backend/app/video_processing/ffmpeg_service.py`
- `backend/app/services/processing_service.py`
- `backend/app/api/v1/events.py`
- `frontend/src/timeline/SurgicalTimeline.tsx`
Files modified:
- `.env.example`, `backend/requirements.txt`, `backend/app/core/config.py`, `backend/app/database/session.py`, `backend/app/models/video.py`, `backend/app/schemas/video.py`, `backend/app/services/video_service.py`, `backend/app/api/v1/health.py`, `backend/app/api/v1/videos.py`, `backend/app/api/v1/router.py`, `backend/tests/test_api.py`
- `frontend/src/types/video.ts`, `frontend/src/lib/api.ts`, `frontend/src/stores/useLessonStore.ts`, `frontend/src/video-player/SurgicalVideoPlayer.tsx`, `frontend/src/pages/LibraryPage.tsx`, `frontend/src/pages/LessonWorkspacePage.tsx`
- `docs/DEPENDENCIES.md`, `docs/KNOWN_ISSUES.md`, `docs/INSTALLATION.md`, `docs/TASKS.md`, `docs/CHANGELOG.md`, `docs/AI_HANDOFF.md`
Changes made:
- Installed portable FFmpeg/FFprobe `9.1-essentials_build` to `E:\tools\ffmpeg\` and Milestone 2 CV packages (`ffmpeg-python`, `opencv-python`, `numpy`, `pillow`).
- Added FFprobe metadata extraction (`duration_seconds`, `fps`, `width`, `height`, `codec`), JPEG thumbnail generation, and single-pass `showinfo` `pts_time` timestamped frame extraction.
- Added `ExtractedFrame` and `SurgicalEvent` tables (with SQLite incremental column migration for `videos`) and endpoints for processing, thumbnail serving, frame listing/images, and timeline event CRUD.
- Added interactive `SurgicalTimeline` UI with clickable frame ticks, event markers, frame thumbnail strip, player seek synchronization, and timestamped study notes.
Dependencies added or removed:
- Added `ffmpeg-python==0.2.0`, `future==1.0.0`, `opencv-python==5.1.0.95`, `numpy==2.5.5`, `pillow==13.0.0`.
Reason for modification: Implement Milestone 2 deliverable (video processing and timestamped event timeline).
Testing performed:
- `E:\Surgical-AI\backend\.venv\Scripts\python.exe -m pytest E:\Surgical-AI\backend\tests -v`
- `npm --prefix E:\Surgical-AI\frontend run build`
Test results:
- `pytest`: 4 passed in 3.69s (including synthetic H.264 MP4 generation via FFmpeg, metadata probing, thumbnail JPEG validation, monotonically ordered frame extraction, user note persistence across reprocessing, and cascade deletion).
- `npm run build`: `tsc -b && vite build` succeeded in 5.35s (`dist/assets/index-jUU-2esS.js`, `325.63 kB`).
Known issues:
- `ffmpeg` is placed at `E:\tools\ffmpeg\` (auto-detected by backend) rather than global system `PATH`.
- Docker / PostgreSQL + pgvector not yet installed for Milestone 4.

---

## [0.1.0-milestone1] — Milestone 1: Foundation

Date: 2026-11-24
Version: 0.1.0
Feature: Milestone 1 Foundation (Project scaffolding, FastAPI backend, video upload & HTTP Range playback, React TypeScript workspace)
Files created:
- Root: `.gitignore`, `.env.example`, `docker-compose.yml`, `README.md`, `models/README.md`
- Docs: `docs/AI_HANDOFF.md`, `docs/PROJECT_OVERVIEW.md`, `docs/ARCHITECTURE.md`, `docs/INSTALLATION.md`, `docs/CHANGELOG.md`, `docs/TASKS.md`, `docs/DECISIONS.md`, `docs/KNOWN_ISSUES.md`, `docs/DEPENDENCIES.md`, `docs/RESEARCH_REFERENCES.md`, `docs/DATASETS.md`
- Backend: `backend/requirements.txt`, `backend/requirements-dev.txt`, `backend/app/main.py`, `backend/app/core/config.py`, `backend/app/database/session.py`, `backend/app/models/video.py`, `backend/app/schemas/health.py`, `backend/app/schemas/video.py`, `backend/app/services/video_service.py`, `backend/app/api/v1/health.py`, `backend/app/api/v1/videos.py`, `backend/app/api/v1/router.py`, `backend/tests/test_api.py`
- Frontend: `frontend/package.json`, `frontend/package-lock.json`, `frontend/tsconfig.json`, `frontend/tsconfig.app.json`, `frontend/tsconfig.node.json`, `frontend/vite.config.ts`, `frontend/index.html`, `frontend/src/vite-env.d.ts`, `frontend/src/index.css`, `frontend/src/main.tsx`, `frontend/src/App.tsx`, `frontend/src/types/video.ts`, `frontend/src/lib/api.ts`, `frontend/src/stores/useLessonStore.ts`, `frontend/src/components/Layout.tsx`, `frontend/src/components/VideoUploadCard.tsx`, `frontend/src/video-player/SurgicalVideoPlayer.tsx`, `frontend/src/pages/LibraryPage.tsx`, `frontend/src/pages/LessonWorkspacePage.tsx`
Files modified:
- `backend/requirements.txt` (updated `sqlalchemy` to `sqlalchemy[asyncio]` to include `greenlet`)
Changes made:
- Initialized Git repository and modular directory tree.
- Implemented FastAPI backend with `/api/v1/health`, `/api/v1/videos/upload`, `/api/v1/videos`, `/api/v1/videos/{id}`, `/api/v1/videos/{id}/metadata`, `/api/v1/videos/{id}/stream` (HTTP 206 byte-range streaming), and `/api/v1/videos/{id}` DELETE.
- Implemented React + TypeScript + Vite + Tailwind student library and lesson workspace with HTML5 video player supporting play/pause, seek, ±10s skip, 0.5x–2x playback speed, duration display, mute, fullscreen, and automatic browser-detected dimension/duration metadata persistence.
Dependencies added or removed:
- Added Python Milestone 1 web/async-DB/test packages in `backend/.venv` (see `docs/DEPENDENCIES.md`).
- Added Frontend React/Vite/Tailwind/Router/Query/Zustand/Axios/Lucide packages in `frontend/node_modules` (see `docs/DEPENDENCIES.md`).
Reason for modification: Complete Milestone 1 deliverable (working local upload + playback application).
Testing performed:
- `E:\Surgical-AI\backend\.venv\Scripts\python.exe -m pytest E:\Surgical-AI\backend\tests -v`
- `npm --prefix E:\Surgical-AI\frontend run build`
- Live Uvicorn (`127.0.0.1:8000`) + Vite dev server (`127.0.0.1:5173`) startup and HTTP health/proxy verification.
Test results:
- `pytest`: 3 passed in 2.11s (`test_health_endpoint`, `test_video_upload_list_stream_metadata_and_delete`, `test_rejects_unsupported_extension_and_empty_file`).
- `npm run build`: TypeScript `tsc -b` + Vite production bundle succeeded in 8.36s.
- Live stack check: `GET http://127.0.0.1:8000/api/v1/health` and `GET http://127.0.0.1:5173/api/v1/health` returned `200 OK` (`status=ok`, `database_status=connected`, `storage_writable=true`); `GET http://127.0.0.1:5173/` returned `200 OK`.
Known issues:
- `ffmpeg` and `docker` are not yet installed on the host (`ffmpeg_available=false`).
- `C:\` drive had ~4.3 GB free at project start; keep `.venv`, storage, and caches on `E:\Surgical-AI`.
