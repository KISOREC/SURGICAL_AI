# Licensing Architecture & Administration — Surgical AI v0.1

## 1. Open-Source vs. Source-Available Policy

Team **NEURAL ADMINS** publishes Surgical AI publicly on GitHub for code inspection, architecture transparency, and educational review, **without** granting unrestricted open-source (`MIT`, `Apache 2.0`, `GPL`) copying or commercial redistribution rights.

See [PROPOSED_LICENSE_DRAFT.md](../PROPOSED_LICENSE_DRAFT.md) for the draft terms awaiting formal owner approval.

---

## 2. Trusted Licensing Architecture

```text
Surgical AI UI (React)
        │  (hydrates /api/v1/licensing/status; never trusts localStorage keys)
        ▼
FastAPI Entitlement Gate (require_feature -> Ed25519 public-key verification)
        │
        ▼
Server-Side Licensing Authority (licensing_service + licensing_authority.db)
  ├── InstallationTrial       (persistent 36,000s / 10h counter per installation)
  ├── IssuedLicense           (HMAC-SHA256 hashed activation keys, expiry, revocation, plan)
  ├── LicenseActivation       (device-slot bindings + deactivation transfer support)
  └── LicenseAuditEvent       (audit log: heartbeats, activations, failures, rate limits, revocations)
        │
        ▼
Ed25519 Private Key (server-side only, gitignored PEM) ──▶ Signed Token ──▶ Verified via Public Key
```

### Key Cryptographic & Security Controls
- **Ed25519 Asymmetric Signatures:** Entitlement payloads are signed server-side (`private_ed25519.pem`) and verified using the public verification key (`public_ed25519.pem`). Tampered or expired tokens fail verification with HTTP `401`.
- **Hashed Keys at Rest:** Activation keys (`SURG-XXXX-XXXX-XXXX-XXXX`) are normalized and hashed via `HMAC-SHA256(LICENSE_KEY_PEPPER, key)`. Raw keys are never persisted.
- **Brute-Force Rate Limiting:** `POST /api/v1/licensing/activate` enforces `5` attempts per `60s` sliding window (`HTTP 429` + audit log).
- **Protected Admin Endpoints:** `/api/v1/licensing/admin/*` require a strong `LICENSE_ADMIN_TOKEN` (`X-Admin-Token` verified via `hmac.compare_digest`) and return `HTTP 503` if left unconfigured.
- **Central Feature Policy ([policy.py](../backend/app/licensing/policy.py)):**
  - `public`: Browse Lesson Library, watch existing videos, inspect saved frames/notes/summaries, download WebVTT captions, manage trial/activation.
  - `trial_or_activated`: Video upload & FFmpeg extraction, Curriculum Lesson & Offline Narration, RAG Q&A, Visual Annotations, Live Webcam Simulation & Synchronized Replay.
  - `activated_only`: Combined MP4 Bundle Export (`/export-combined`), Custom Curriculum Knowledge Authoring (`POST /api/v1/knowledge`), Verified Phase Annotation Bulk Import (`POST /phases/import`), and unlimited runtime without trial limits.

---

## 3. Issuing, Inspecting & Revoking Keys (Administrator Guide)

Never commit production keys or admin tokens to Git. Use either the **offline CLI** or authenticated admin HTTP routes.

### Offline Administrator CLI (`scripts/license_admin.py`)

Issue a 1-year, single-device Educator Pro license key:
```powershell
E:\Surgical-AI\backend\.venv\Scripts\python.exe E:\Surgical-AI\scripts\license_admin.py issue --plan educator_pro --max-devices 1 --days 365 --notes "Medical Simulation Dept"
```
List active/revoked licenses (shows `key_hint`, plan, device slots — never plaintext keys):
```powershell
E:\Surgical-AI\backend\.venv\Scripts\python.exe E:\Surgical-AI\scripts\license_admin.py inspect
```
Revoke a license immediately:
```powershell
E:\Surgical-AI\backend\.venv\Scripts\python.exe E:\Surgical-AI\scripts\license_admin.py revoke --id <LICENSE_UUID>
```
Inspect recent licensing audit events:
```powershell
E:\Surgical-AI\backend\.venv\Scripts\python.exe E:\Surgical-AI\scripts\license_admin.py events --limit 30
```

### Device Deactivation & Transfer
On the `/license` screen (or via `POST /api/v1/licensing/deactivate`), clicking **Deactivate Device Slot** releases the device binding cleanly so the same license key can be activated on another workstation within its `max_devices` limit.
