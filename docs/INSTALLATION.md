# Installation Guide — Surgical AI v0.1

## Verified Target Environment

- **OS:** Windows 11 (CPU-first runtime, zero paid cloud API keys required)
- **Python:** `3.12.9` (target compatibility: Python 3.11+)
- **Node.js:** `v24.20.0` / `npm 11.19.0`
- **FFmpeg:** `9.1-essentials_build` (`ffmpeg.exe`, `ffprobe.exe` installed at `E:\tools\ffmpeg\` or on `PATH`)
- **Disk Note:** Place `.venv`, uploaded media, and `storage/` on a volume with ample free space (e.g., `E:\Surgical-AI`).

---

## 1. Clone & Environment Configuration

```powershell
git clone https://github.com/KISOREC/SURGICAL_AI.git
cd SURGICAL_AI
Copy-Item .env.example .env
```

Review `.env` and replace placeholder security values locally:
- `LICENSE_KEY_PEPPER` — Strong random string used to hash activation keys at rest.
- `LICENSE_ADMIN_TOKEN` — Strong random secret protecting `/api/v1/licensing/admin/*` (leave empty if you only use `scripts/license_admin.py` locally).
- **Never commit `.env`, `*.pem`, `*.db`, or `storage/licensing/`.**

---

## 2. Backend Setup (Python CPU-First)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --no-cache-dir -r requirements.txt -r requirements-dev.txt
```

Start the FastAPI backend:
```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Verify API health:
```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/v1/health
```

---

## 3. Frontend Setup (React + TypeScript + Vite)

In a second terminal:
```powershell
cd frontend
npm install
npm run dev
```

Open `http://127.0.0.1:5173` (you can immediately start your 10-hour trial or activate a key at `/license`).

---

## 4. Database Setup & Backup (Local SQLite vs. Optional PostgreSQL)

- **Default Local Mode:** Zero setup needed — FastAPI automatically initializes `storage/surgical_ai.db` (lessons/videos/simulations) and `storage/licensing/licensing_authority.db` (trials/licenses/audit logs).
- **Backup:** Stop the backend server cleanly, then copy `storage/surgical_ai.db`, `storage/licensing/`, and `storage/videos/` to an offline encrypted backup drive.
- **Optional PostgreSQL + `pgvector`:** Start `docker compose up -d` and set `DATABASE_URL=postgresql+asyncpg://surgical_ai:surgical_ai_dev@localhost:5432/surgical_ai` in `.env`.

---

## 5. Issuing Activation Keys (Administrator Quickstart)

```powershell
.\backend\.venv\Scripts\python.exe .\scripts\license_admin.py issue --plan educator_pro --max-devices 1 --days 365
```

See [docs/LICENSING.md](LICENSING.md) for key revocation, inspection, and security details.
