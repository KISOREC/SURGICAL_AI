# Security Policy — Surgical AI

## Supported Version

| Version | Supported |
| :--- | :--- |
| `v0.1` | Yes (Local-first CPU educational release) |

## Architectural Security Boundaries & Honest Limitations

Because `https://github.com/KISOREC/SURGICAL_AI` is a **publicly readable repository**, the application explicitly follows these security principles:

1. **No Client-Side Trust Boundaries**
   - Frontend `localStorage` flags, client timers, and UI buttons are purely informational.
   - All privileged processing endpoints enforce server-side checks (`require_feature(...)` in `backend/app/licensing/dependencies.py`) backed by the licensing database and Ed25519 signature verification.
2. **Server-Side Asymmetric Signing & Key Hygiene**
   - Private Ed25519 signing keys (`storage/licensing/private_ed25519.pem`), `LICENSE_KEY_PEPPER`, and `LICENSE_ADMIN_TOKEN` remain strictly server-side and are excluded via `.gitignore`.
   - Issued activation keys are hashed at rest using `HMAC-SHA256` with `LICENSE_KEY_PEPPER`; plaintext keys are shown only once upon issuance.
   - The application verifies signed entitlement tokens exclusively against the Ed25519 public key (`public_ed25519.pem`).
3. **Abuse & Brute-Force Protection**
   - `POST /api/v1/licensing/activate` enforces sliding-window rate limiting (`5` attempts per `60s`, returning `429 Too Many Requests`).
   - Implausible heartbeat intervals (`< 0s` or `> 120s`) are rejected (`400`) and logged in `LicenseAuditEvent`.
   - Administrative endpoints (`/api/v1/licensing/admin/*`) are disabled (`503`) unless `LICENSE_ADMIN_TOKEN` is configured, and verify tokens via constant-time `hmac.compare_digest`.
4. **Honest Public-Repo Threat Model**
   - No software whose complete source code is cloned and executed purely on an untrusted machine can prevent a user with root access from modifying their own local checkout. Meaningful commercial enforcement therefore relies on deploying privileged services and the licensing authority on a trusted remote server rather than trusting unverified self-hosted binaries.
5. **Privacy & Medical Safety**
   - Browser webcam streams (`MediaDevices`) and optional recordings stay local by default and require explicit user consent before recording.
   - Surgical AI is strictly educational and must never be connected to live surgical patient care.

## Reporting a Security Vulnerability

**Do not open public GitHub issues for exposed secrets, key bypasses, or security vulnerabilities.**
Contact the Team **NEURAL ADMINS** maintainers privately through repository security advisories (`Security -> Advisories` on GitHub).
