# Known Issues & Limitations — Surgical AI

## Active Environment Limitations

1. **Limited Free Space on `C:\` (~3.5–4.3 GB free)**
   - **Impact:** Large pip caches, Docker images, or HuggingFace caches on `C:\` could exhaust disk space.
   - **Workaround:** Keep `.venv`, `E:\tools\ffmpeg`, `models/`, and `storage/` on `E:\Surgical-AI`, and pass `--no-cache-dir` to `pip` with `TMP`/`TEMP` on `E:\`.

2. **FFmpeg Portable Placement (`E:\tools\ffmpeg\`)**
   - **Status:** Resolved for application use. FFmpeg `9.1-essentials_build` is installed at `E:\tools\ffmpeg\` and auto-detected by `backend/app/video_processing/ffmpeg_service.py` (or configurable via `FFMPEG_PATH` / `FFPROBE_PATH`).

3. **Docker / PostgreSQL / Ollama Not Installed Locally**
   - **Impact:** Native PostgreSQL `pgvector` and local Ollama LLM inference are inactive on this host.
   - **Workaround:** Application runs offline via SQLite (`aiosqlite`) with JSON cosine RAG retrieval and `GroundedTemplateAdapter`; `docker-compose.yml` is ready for `pgvector/pgvector:pg16` when Docker is available.

4. **No Dedicated NVIDIA GPU Confirmed**
   - **Impact:** Training and heavy transformer inference cannot run fast locally.
   - **Workaround:** CPU-first runtime (`torch==2.15.0+cpu`); dataset training uses Google Colab or Kaggle (`research/phase_recognition/train_mstcn_cholec80.py`).

## Application Limitations (v0.1 Milestone 5.1)

- **Phase & Instrument Checkpoints Absent:** No trained Cholec80/CholecT50 weights exist in `models/phase/` or `models/instruments/` yet, so automated visual phase/instrument classification reports `checkpoint_required` and does not inspect pixels.
- **Browser Range Abort Log:** Standard HTML5 `<video>` byte-range preloading/seeking logs an expected `net::ERR_ABORTED` on initial cancelled range requests in Chromium network monitors when scrubbing or loading metadata.
- **Quiz Persistence Scope:** Self-check quiz answers persist per video in browser `localStorage` (`surgical_ai_quiz_<videoId>`) rather than a server-side user profile table in v0.1.
