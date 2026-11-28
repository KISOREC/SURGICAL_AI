# Contributing to Surgical AI

Thank you for reviewing **Surgical AI** by Team **NEURAL ADMINS** (`https://github.com/KISOREC/SURGICAL_AI`).

## Important Licensing Notice

Surgical AI uses a **source-available** distribution model (see [PROPOSED_LICENSE_DRAFT.md](PROPOSED_LICENSE_DRAFT.md) and [docs/LICENSING.md](docs/LICENSING.md)). External contributions are reviewed strictly under agreement with the repository owner.

## Contribution Rules

1. **Educational & Simulation Scope Only**
   - Never add claims of clinical navigation, surgical skill grading, or unverified anatomical/instrument detections.
2. **Privacy & Data Hygiene**
   - **Never** commit real patient videos, clinical recordings, `.env` secrets, `.pem`/`.key` signing files, or local `.db` SQLite databases.
   - Keep generated frames, thumbnails, videos, and license authority files strictly inside gitignored `storage/`.
3. **Architecture & Code Quality**
   - Inspect [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [docs/AI_HANDOFF.md](docs/AI_HANDOFF.md), and [docs/DECISIONS.md](docs/DECISIONS.md) before modifying code.
   - Preserve existing Milestone 1–7.1 behavior unless explicitly fixing verified defects.
4. **Mandatory Local Verification**
   - Run backend tests:
     ```powershell
     E:\Surgical-AI\backend\.venv\Scripts\python.exe -m pytest E:\Surgical-AI\backend\tests -v
     ```
   - Run frontend type-check & production build:
     ```powershell
     npm --prefix E:\Surgical-AI\frontend run build
     ```
