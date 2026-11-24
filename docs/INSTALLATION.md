# Installation Guide — Surgical AI

## Verified Target Environment

- **OS:** Windows 11
- **Python:** Detected `3.12.9` (target spec: Python 3.11+; compatible dependencies selected)
- **Node.js:** Detected `v24.20.0` / `npm 11.19.0`
- **GPU:** Not detected (`nvidia-smi` unavailable) — CPU-first configuration
- **Disk Note:** Keep virtual environments and dependencies on `E:\Surgical-AI` due to limited free space on `C:\` (~4.3 GB free at setup time).

## 1. Backend Setup (Python CPU-First)

Run from `E:\Surgical-AI\backend`:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --no-cache-dir -r requirements.txt -r requirements-dev.txt
```

Copy environment variables (from `E:\Surgical-AI`):

```powershell
Copy-Item .env.example .env
```

Start the FastAPI backend:

```powershell
cd E:\Surgical-AI\backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Verify health endpoint:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/v1/health
```

## 2. Frontend Setup (React + Vite)

Run from `E:\Surgical-AI\frontend`:

```powershell
npm install
npm run dev
```

Open `http://localhost:5173` in a browser.

## 3. Optional PostgreSQL + pgvector via Docker

When Docker Desktop is installed:

```powershell
docker compose up -d
```

Then update `DATABASE_URL` in `.env` to:

```env
DATABASE_URL=postgresql+asyncpg://surgical_ai:surgical_ai_dev@localhost:5432/surgical_ai
```

## 4. FFmpeg (Installed for Milestone 2+)

FFmpeg `9.1-essentials_build` is installed at `E:\tools\ffmpeg\` (`ffmpeg.exe`, `ffprobe.exe`) to preserve space on `C:\`. The backend auto-detects `E:\tools\ffmpeg\`, `PATH`, or explicit `FFMPEG_PATH` / `FFPROBE_PATH` in `.env`.
