# Dependencies — Surgical AI

This file tracks installed packages, exact verified versions, installation commands, and rationale.

## Host Runtime Versions (Verified 2026-11-24)

- **Python:** `3.12.9` (`C:\Users\Kisore\AppData\Local\Programs\Python\Python312\`)
- **Node.js:** `v24.20.0`
- **npm:** `11.19.0`
- **Git:** `2.56.0.windows.2`

## Backend Python Packages (`E:\Surgical-AI\backend\.venv`)

Install command:
```powershell
python -m venv E:\Surgical-AI\backend\.venv
E:\Surgical-AI\backend\.venv\Scripts\python.exe -m pip install --no-cache-dir -r E:\Surgical-AI\backend\requirements.txt -r E:\Surgical-AI\backend\requirements-dev.txt
```

Verified `pip freeze` versions:
- `fastapi==0.165.0` — REST API framework
- `uvicorn==0.54.0` — ASGI server
- `pydantic==2.14.4` / `pydantic_core==2.50.5` — Schema validation
- `pydantic-settings==2.16.3` — `.env` configuration management
- `python-multipart==0.0.34` — Multipart video file uploads
- `SQLAlchemy==2.1.9` (`[asyncio]`) — Async ORM
- `greenlet==3.5.6` — Required by `sqlalchemy[asyncio]`
- `aiosqlite==0.22.1` — Local zero-Docker async SQLite driver (Milestone 1 default)
- `asyncpg==0.32.0` — Async PostgreSQL driver (target Docker/Postgres runtime)
- `alembic==1.20.1` — Database migrations
- `pgvector==0.5.1` — Vector column support for Milestone 4 RAG
- `aiofiles==24.1.0` — Async chunked disk streaming
- `httpx==0.28.1` — Async HTTP client and FastAPI test client
- `pytest==8.4.2` / `pytest-asyncio==0.26.0` — Automated async API test suite
- `ffmpeg-python==0.2.0` (`future==1.0.0`) — FFmpeg wrapper support
- `opencv-python==5.1.0.95` — Computer vision frame/video support
- `numpy==2.5.5` — Array math for CV/vision pipelines
- `pillow==13.0.0` — Image dimension inspection and processing
- `torch==2.15.0+cpu` — CPU-only PyTorch (`--index-url https://download.pytorch.org/whl/cpu`)
- `torchvision==0.29.2+cpu` — CPU-only TorchVision (`MobileNetV3-Small` backbone & transforms)
- `filelock==4.2.4`, `fsspec==2026.9.0`, `jinja2==3.1.6`, `mpmath==1.3.0`, `networkx==3.7`, `setuptools==78.1.0`, `sympy==1.14.0` — PyTorch runtime dependencies
- `pyttsx3==2.99` (`comtypes==1.5.0`, `pypiwin32==223`, `pywin32==312`) — Offline Windows SAPI5 Text-to-Speech synthesis
- `faster-whisper==1.2.1` (`ctranslate2==4.9.1`, `onnxruntime==1.32.0`, `av==19.0.2`, `huggingface-hub==2.4.0`, `tokenizers==0.23.3`) — Optional CPU audio transcription for surgical videos with speech tracks
- `cryptography==50.0.2` (`cffi==2.1.1`, `pycparser==3.12`) — Ed25519 asymmetric entitlement signing & verification

## External Tools (`E:\tools\ffmpeg`)

- `ffmpeg` / `ffprobe` `9.1-essentials_build-www.gyan.dev` installed to `E:\tools\ffmpeg\` (auto-detected by `backend/app/video_processing/ffmpeg_service.py`)

## Frontend Node Packages (`E:\Surgical-AI\frontend`)

Install command:
```powershell
npm --prefix E:\Surgical-AI\frontend install
```

Verified `npm list --depth=0` versions:
- `react@18.3.1` / `react-dom@18.3.1` — UI library
- `typescript@5.9.3` — Static typing
- `vite@6.4.6` / `@vitejs/plugin-react@4.7.0` — Dev server & production bundler
- `tailwindcss@4.3.5` / `@tailwindcss/vite@4.3.5` — Utility CSS
- `react-router-dom@7.18.7` — Client-side routing
- `@tanstack/react-query@5.108.4` — Server state & API caching
- `zustand@5.1.0` — Playback/lesson client state
- `axios@1.21.1` — HTTP client with upload progress tracking
- `lucide-react@0.468.0` — UI icons
- `@types/react@18.3.31` / `@types/react-dom@18.3.7` — TypeScript definitions

## Deferred Dependencies (Upcoming Milestones)

- **Milestone 4 Optional:** `faster-whisper` (audio transcription if videos include speech tracks), `Ollama` (`qwen2.5:3b-instruct` optional local LLM)
- **Milestone 5+:** `three`, `@react-three/fiber`, `@react-three/drei`, `recharts`
