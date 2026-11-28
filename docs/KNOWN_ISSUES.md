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

## Application Limitations (v0.1 Milestones 6.1 & 6.2)

- **Phase & Instrument Checkpoints Absent (`Instrument Detection Unavailable`):** No trained Cholec80/CholecT50 weights exist in `models/phase/` or `models/instruments/` yet, so automated visual phase/instrument classification displays `Instrument Detection Unavailable` (`checkpoint_required`) and does not inspect pixels.
- **ArUco Tracking 2D-Only Without Camera Calibration:** `OpenCVArucoTracker` (`DICT_4X4_50`) detects normalized `[0..1]` 2D corners/centers only (`calibrated_3d_pose=False`); 3D pose or physical simulator skill scoring requires checkerboard camera intrinsics calibration (see `docs/SIMULATION_ARUCO_GUIDE.md`).
- **Device Switching When Secondary Camera Is Busy in OS:** On multi-camera Windows systems where another local virtual/physical camera source (`HP Wide Vision` or unstarted `OBS Virtual Camera`) is occupied or inactive, Chromium returns `Device in use` (`NotReadableError`), which the UI surfaces safely while letting users switch back to the working camera.
- **Session Input Defaults When Reopening Saved Sessions:** Selecting an existing session from `Saved Simulation Sessions` loads the persisted session's `Active Session` header, evidence, summary, and duration cleanly, while leaving the `"Create New Session"` form title textbox ready for creating new sessions.
- **Stage 7.1 Q&A Panel Async Height Shift (Minor UX):** When submitting a question in `StudentQAPanel` asynchronously expands the answer card, elements directly below (`SelfCheckQuizPanel`) shift downward on initial expand; harmless visually and left intentionally minimal during Stage 7.1 integration.
- **Browser Range & Audio Seek Abort Logs:** Standard HTML5 `<video>` / `<audio>` byte-range preloading and rapid scrubbing log expected `net::ERR_ABORTED` on cancelled range requests in Chromium network monitors; transient `AbortError` promise rejections are now handled silently without false UI error alerts.
- **Quiz Persistence Scope:** Self-check quiz answers persist per video in browser `localStorage` (`surgical_ai_quiz_<videoId>`) rather than a server-side user profile table in v0.1.
- **Public Source vs. Self-Hosted Threat Boundary:** Because GitHub hosts readable source code for local educational builds, commercial SaaS-grade copy protection requires running the licensing authority and privileged APIs on an operator-controlled server rather than purely self-hosted local execution.
- **Pending Owner Legal Review (`PROPOSED_LICENSE_DRAFT.md`):** A final legally binding `LICENSE` file is intentionally withheld until Team NEURAL ADMINS / KISOREC reviews and approves the source-available draft.
- **Starlette Deprecated HTTP Status Constant Warnings (Stage 7.2):** `videos.py` still references `HTTP_422_UNPROCESSABLE_ENTITY` and `HTTP_413_REQUEST_ENTITY_TOO_LARGE` (emitting 3 harmless Starlette deprecation warnings in pytest); functional behavior is unaffected.
- **Interactive Chrome DevTools Walkthrough Pending Host Remote Debugging (`DevToolsActivePort` Unavailable):** Automated backend/API/Judge-Demo/Stage 7.2 tests (`19 passed`), TypeScript/Vite code-split production build (`6.90s`), and live backend/frontend HTTP checks succeeded; live Chrome DevTools walkthrough & fresh Judge Demo UI screenshots await enabling `chrome://inspect/#remote-debugging` on the host.
- **Historical Simulation Session Without Video File:** One pre-existing simulation row (`90161ae9-48a3-49c3-91c8-629242ed6fa9`) retains a historical `recorded_video_id` whose record is absent in `surgical_ai.db`; clicking it renders the workspace fallback screen linking cleanly back to the Video Library rather than crashing.
