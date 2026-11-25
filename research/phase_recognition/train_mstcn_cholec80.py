"""Colab/Kaggle GPU training & export template for Cholec80 MS-TCN baseline.

This script is NOT invoked by the local Surgical AI runtime. Run it in a free
Google Colab or Kaggle GPU session after obtaining official Cholec80 dataset
access from CAMMA (http://camma.u-strasbg.fr/datasets), then copy the exported
`mstcn_cholec80.pt` and `manifest.json` into `models/phase/`.
"""

from __future__ import annotations

import json
from pathlib import Path


EXPORT_LABELS = [
    "preparation",
    "calot_triangle_dissection",
    "clipping_cutting",
    "gallbladder_dissection",
    "gallbladder_packaging",
    "cleaning_coagulation",
    "gallbladder_retraction",
]


def write_export_manifest(
    output_dir: Path,
    checkpoint_filename: str = "mstcn_cholec80.pt",
    model_version: str = "v0.1-cholec80",
) -> Path:
    """Write a manifest.json compatible with MSTCNCheckpointAdapter."""
    output_dir.mkdir(parents=True, exist_ok=True)
    manifest = {
        "adapter_name": "mstcn_mobilenetv3_cpu",
        "model_version": model_version,
        "architecture": "MobileNetV3-Small + MS-TCN (CPU PyTorch)",
        "procedure_scope": "laparoscopic_cholecystectomy",
        "checkpoint_file": checkpoint_filename,
        "num_stages": 2,
        "num_layers": 4,
        "num_f_maps": 64,
        "labels": EXPORT_LABELS,
        "dataset": "Cholec80 (CC BY-NC-SA 4.0)",
    }
    manifest_path = output_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest_path


if __name__ == "__main__":
    print(
        "Colab/Kaggle MS-TCN training template ready. "
        "Obtain official Cholec80 access before running dataset training."
    )
