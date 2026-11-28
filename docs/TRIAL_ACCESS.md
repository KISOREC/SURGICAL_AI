# 10-Hour Cumulative Trial Policy — Surgical AI v0.1

## Overview

Surgical AI v0.1 includes a **10-hour (36,000 seconds) cumulative evaluation trial** enforced by the backend licensing authority (`storage/licensing/licensing_authority.db`).

## Trial States

1. **`NOT_STARTED`** — Fresh installation before clicking **Start 10-Hour Trial**. Existing sample/saved media can be viewed, while processing/simulation creation stays locked.
2. **`ACTIVE`** — Trial running. The visible UI reports usage heartbeats every 30 seconds; the server tracks consumed seconds (`consumed_seconds`) and returns remaining time (`trial_remaining_seconds`).
3. **`PAUSED`** — Triggered when the user clicks **Pause Trial**, switches away/hides the tab, or closes the browser (`navigator.sendBeacon('/api/v1/licensing/trial/pause')`). Closed/idle time never consumes allowance.
4. **`EXPIRED`** — Triggered when `consumed_seconds >= 36000`. Protected upload, AI generation, Q&A, and live simulation creation lock (`HTTP 402` + Access Screen banner).
5. **`ACTIVATED`** — Unlocked via a validated license key (`POST /api/v1/licensing/activate`).

## Integrity, Heartbeat Validation & Anti-Reset Guarantees

- **Server-Side Persistence:** Usage counters live in `InstallationTrial` inside `storage/licensing/licensing_authority.db` keyed by a persistent `installation_id` (`storage/licensing/installation_id`). Deleting browser `localStorage`, cookies, or cache **does not reset remaining trial time**.
- **Implausible Heartbeat Rejection:** Negative deltas or jumps `> 120s` per heartbeat are rejected (`HTTP 400`, code `implausible_heartbeat`) and recorded in `LicenseAuditEvent`.
- **Offline Usage Policy:** Each signed trial entitlement token includes an explicit `15-minute` offline grace window (`TRIAL_OFFLINE_GRACE_SECONDS=900`). Unlimited offline trial time is disabled.
- **Fair Data Ownership:** Trial expiration **never deletes** user videos, study notes, frame samples, or simulation recordings; saved items remain viewable and `.vtt` captions remain exportable.
