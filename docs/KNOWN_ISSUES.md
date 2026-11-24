# Known Issues & Limitations — Surgical AI

## Active Environment Limitations

1. **Limited Free Space on `C:\` (~4.3 GB free)**
   - **Impact:** Large pip caches, Docker images, or HuggingFace caches in `%USERPROFILE%` on `C:\` could exhaust disk space.
   - **Workaround:** Create `.venv` on `E:\Surgical-AI\backend\.venv`, pass `--no-cache-dir` to `pip`, and configure `HF_HOME` / `TORCH_HOME` on `E:\` in future milestones.

2. **FFmpeg Portable Placement (`E:\tools\ffmpeg\`)**
   - **Status:** Resolved for application use. FFmpeg `9.1-essentials_build` is installed at `E:\tools\ffmpeg\` and auto-detected by `backend/app/video_processing/ffmpeg_service.py` (or configurable via `FFMPEG_PATH` / `FFPROBE_PATH`), though `ffmpeg` is not on the global Windows system `PATH`.

3. **Docker / PostgreSQL Not Installed**
   - **Impact:** `pgvector` semantic retrieval (Milestone 4) requires PostgreSQL with the `vector` extension.
   - **Workaround:** Milestone 1 uses local async SQLite (`aiosqlite`) with SQLAlchemy ORM; `docker-compose.yml` is ready for `pgvector/pgvector:pg16` once Docker is available.

4. **No Dedicated NVIDIA GPU Confirmed**
   - **Impact:** Training and heavy transformer inference cannot run fast locally.
   - **Workaround:** CPU-first runtime architecture; GPU training/experiments will use Google Colab or Kaggle.

## Application Limitations (v0.1 Milestone 1)

- No AI phase recognition, narration, or annotation overlays are active yet (planned for Milestones 3–5).
- `.mov` browser playback depends on codec support in the user's browser (H.264/AAC `.mp4` has broadest cross-browser compatibility; FFmpeg transcoding/probing will be added in Milestone 2).
