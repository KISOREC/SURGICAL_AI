# Surgical AI (v0.1) — Team NEURAL ADMINS

**AI-Powered Surgical Education, Simulation Training & Video Understanding Platform**

> [!IMPORTANT]
> **Educational & Simulation-Training Platform Only:** Surgical AI is built strictly for undergraduate medical students (MBBS), medical educators, and simulation trainees. It must **never** be used for real-patient diagnosis, live clinical navigation, surgical safety grading, or in place of qualified surgical supervision.

Repository: https://github.com/KISOREC/SURGICAL_AI

---

## Project Overview

Surgical AI v0.1 is a local-first, CPU-compatible platform built by Team **NEURAL ADMINS**. Rather than acting as a passive video player, it transforms recorded surgical procedures and live webcam/box-trainer practice sessions into structured, curriculum-guided, evidence-grounded lessons with synchronized narration audio, captions, annotations, student Q&A, and self-check quizzes.

---

## Screenshots

| Lesson Library & Licensed Mode | Curriculum-Guided Lesson Workspace |
| :---: | :---: |
| ![Lesson Library](docs/screenshots/lesson_library.png) | ![Lesson Workspace](docs/screenshots/lesson_workspace.png) |

| Live Simulation Studio (2D Experimental) | 10-Hour Trial & Access Banner |
| :---: | :---: |
| ![Live Simulation](docs/screenshots/live_simulation.png) | ![Trial Access Banner](docs/screenshots/trial_access_banner.png) |

---

## Key Features (v0.1 Release)

1. **Surgical Video Ingestion & Byte-Range Playback**
   - Upload MP4/MOV procedure recordings with automatic FFmpeg/FFprobe metadata probing, JPEG thumbnail creation, and RFC 7233 HTTP `206` seeking (`0.5x`–`2x` speed).
2. **Timestamped Frame Extraction & Interactive Timeline**
   - Single-pass `pts_time` timestamped frame extraction, broken-image fallbacks, click-to-seek thumbnails, and student study notes.
3. **Curriculum-Guided Surgical Instructor, RAG Q&A & Self-Assessment**
   - Cited local medical knowledge base (`pgvector` + SQLite JSON cosine fallback), 7-stage laparoscopic cholecystectomy **Curriculum-Guided Mode** kept strictly distinct from **Video-Grounded Mode**, offline Windows SAPI5 WAV narration, optional `faster-whisper` transcription, 4-part Q&A evidence labeling (`Frame Extracted`, `Frame Inspected`, `AI Prediction`, `Educator Verified`), and 7 scored self-check MCQs.
4. **Visual Highlighting & Annotations**
   - Normalized `[0..1]` SVG/Canvas overlay engine, spotlight dimming, live `<canvas>` region magnifier, non-spatial uncertainty callouts, and click-to-annotate authoring.
5. **Live Simulation & Synchronized Post-Session Replay**
   - Browser `MediaDevices` webcam interface decoupled from low-FPS (1–3 FPS default, 5 FPS max) frame sampling (`drop_when_busy_keep_latest`), duplicate-frame prevention, clickable Frame Inspector, experimental 2D OpenCV ArUco tracking (`DICT_4X4_50`), live shared-clock instructor WAV narration, pause/resume synchronized `MediaRecorder` with interrupted recording recovery, Post-Session Learning Mode synchronized replay with closed captions (`.vtt`), and optional non-destructive combined MP4 bundle export.
6. **10-Hour Cumulative Trial & Ed25519 License Activation**
   - Server-enforced 10-hour (`36,000s`) cumulative trial (auto-pauses when hidden/closed, persists across restarts, `15-minute` offline continuity window) plus Ed25519-signed activation keys, rate limiting, device slot management, and admin CLI key issuance.

---

## Architecture

Modular local-first monolith with separated Application and Server-Side Licensing Authority databases (see [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)):

```text
Surgical AI UI (React + Vite) ──▶ FastAPI Backend + Feature Entitlement Gate (Ed25519 Verify)
                                      ├── app.db / surgical_ai.db (Videos, Frames, Lessons, Sim)
                                      └── licensing_authority.db  (Trials, Hashed Keys, Audit Log)
```

---

## Technology Stack

- **Frontend:** React 18, TypeScript, Vite 6, Tailwind CSS 4, React Router, TanStack Query, Zustand, Lucide React
- **Backend:** Python 3.12 (3.11+ compatible), FastAPI, Pydantic, SQLAlchemy 2 (async), `aiosqlite` / PostgreSQL + `pgvector`, `cryptography` (Ed25519 + HMAC-SHA256)
- **Media & CPU AI:** FFmpeg/FFprobe (`9.1-essentials_build`), OpenCV (`cv2.aruco`), PyTorch CPU (`2.15.0+cpu`), TorchVision, `faster-whisper`, Windows SAPI5 (`pyttsx3`), optional Ollama (`qwen2.5:3b-instruct`)

---

## Installation Quickstart

Full Windows 11 instructions live in [docs/INSTALLATION.md](docs/INSTALLATION.md):

```powershell
git clone https://github.com/KISOREC/SURGICAL_AI.git
cd SURGICAL_AI
Copy-Item .env.example .env

# 1. Backend
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --no-cache-dir -r requirements.txt -r requirements-dev.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000

# 2. Frontend (second terminal)
cd ..\frontend
npm install
npm run dev
```

Open `http://127.0.0.1:5173`.

---

## Trial, Judge Demo & License Activation

- **10-Hour Cumulative Trial ([docs/TRIAL_ACCESS.md](docs/TRIAL_ACCESS.md)):** Unlocks video upload, FFmpeg frame processing, AI lessons, Q&A, quiz, and live simulation replay for 36,000 cumulative active seconds (`NOT_STARTED` -> `ACTIVE` <-> `PAUSED` -> `EXPIRED`). Closing the browser pauses usage accounting. Expired trials never delete saved videos, study notes, or captions.
- **Authorized Judge Demonstration Mode (Owner-Controlled):** Disabled by default (`JUDGE_DEMO_ENABLED=false`). Event hosts can authorize an uninterrupted demonstration profile strictly via server-side environment variables (`JUDGE_DEMO_ENABLED=true`, `JUDGE_DEMO_PROFILE_NAME`, `JUDGE_DEMO_EVENT_NAME`, optional `JUDGE_DEMO_EXPIRES_AT` UTC timestamp) without exposing admin tokens, hardcoding license keys, or weakening standard licensing.
- **License Key Activation ([docs/LICENSING.md](docs/LICENSING.md)):** Enter an administrator-issued key at `/settings` (or `/license`). Validated against server-side HMAC-SHA256 hashes and returned as an Ed25519-signed entitlement unlocking unlimited runtime, **Combined MP4 Bundle Export**, **Custom Curriculum Knowledge Authoring**, and **Verified Phase Import**.
- **Public Source Security Model ([SECURITY.md](SECURITY.md)):** No frontend timer, query parameter, or `localStorage` flag is trusted as a security boundary. Private signing keys (`*.pem`), peppers, and admin tokens remain strictly gitignored server-side.

---

## Source-Available Status (Pending Final Owner License Approval)

> [!NOTE]
> Public visibility on GitHub allows source inspection and local evaluation, **not** unrestricted open-source copying or commercial redistribution (`MIT` / `Apache 2.0` / `GPL` have **not** been adopted). See [PROPOSED_LICENSE_DRAFT.md](PROPOSED_LICENSE_DRAFT.md) for the draft under owner review.

---

## Project Status & Known Limitations

- **Current Status:** Milestone 7 Stage 7.2 (`e48196e`) & **Judge Demo Edition v0.1** UI + Authorized Demonstration Profile **Implemented** (interactive Chrome DevTools browser walkthrough pending remote debugging activation on host before pushing); **Stage 7.3** awaiting owner approval.
- **Key Limitations ([docs/KNOWN_ISSUES.md](docs/KNOWN_ISSUES.md)):**
  - Pretrained Cholec80/CholecT50 checkpoints are not bundled (`checkpoint_required` / `Instrument Detection Unavailable`); no automated surgical phase or instrument detection is claimed without validated local weights.
  - Experimental OpenCV ArUco tracking reports uncalibrated 2D pixel coordinates only (`calibrated_3d_pose=False`).
  - See [docs/RESEARCH_REFERENCES.md](docs/RESEARCH_REFERENCES.md) and [docs/DATASETS.md](docs/DATASETS.md) for attribution and `CC BY-NC-SA 4.0` dataset restrictions.
