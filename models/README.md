# Models Directory

This directory stores locally exported checkpoints and configuration metadata for Surgical AI.

## Subdirectories

- `phase/` — Temporal surgical phase recognition checkpoints (e.g., MS-TCN baseline or exported models).
- `instruments/` — Instrument detection checkpoints (subject to license review).
- `embeddings/` — Lightweight local embedding models (e.g., `BAAI/bge-small-en-v1.5`).

## Rules

1. **No fabricated weights:** Do not place placeholder files masquerading as trained clinical models.
2. **License verification:** Record source repository, dataset license, and compatibility notes in [docs/RESEARCH_REFERENCES.md](../docs/RESEARCH_REFERENCES.md) before adding checkpoints.
3. **CPU compatibility:** Benchmark local CPU latency and memory on 16 GB RAM before enabling a model by default.
