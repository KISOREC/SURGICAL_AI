# Known Issues & Limitations — Surgical AI

## Active Environment Limitations

1. **Limited Free Space on `C:\` (~4.3 GB free)**
   - **Impact:** Large pip caches, Docker images, or HuggingFace caches in `%USERPROFILE%` on `C:\` could exhaust disk space.
   - **Workaround:** Create `.venv` on `E:\Surgical-AI\backend\.venv`, pass `--no-cache-dir` to `pip`, and configure `HF_HOME` / `TORCH_HOME` on `E:\` in future milestones.

2. **FFmpeg Not Installed on `PATH`**
   - **Impact:** Duration/FPS/resolution probing, thumbnail generation, and frame extraction (Milestone 2) cannot run until FFmpeg is installed.
   - **Workaround:** Milestone 1 uploads and plays MP4/MOV directly via HTML5 `<video>`, where the browser reads container duration. Install FFmpeg prior to Milestone 2.

3. **Docker / PostgreSQL Not Installed**
   - **Impact:** `pgvector` semantic retrieval (Milestone 4) requires PostgreSQL with the `vector` extension.
   - **Workaround:** Milestone 1 uses local async SQLite (`aiosqlite`) with SQLAlchemy ORM; `docker-compose.yml` is ready for `pgvector/pgvector:pg16` once Docker is available.

4. **No Dedicated NVIDIA GPU Confirmed**
   - **Impact:** Training and heavy transformer inference cannot run fast locally.
   - **Workaround:** CPU-first runtime architecture; GPU training/experiments will use Google Colab or Kaggle.

## Application Limitations (v0.1 Milestone 1)

- No AI phase recognition, narration, or annotation overlays are active yet (planned for Milestones 3–5).
- `.mov` browser playback depends on codec support in the user's browser (H.264/AAC `.mp4` has broadest cross-browser compatibility; FFmpeg transcoding/probing will be added in Milestone 2).
