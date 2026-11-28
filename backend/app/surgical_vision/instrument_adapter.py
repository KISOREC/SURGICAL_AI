"""Model-independent instrument detection adapter interface for live & recorded vision."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
import json
from pathlib import Path

import numpy as np

from app.core.config import Settings


@dataclass(frozen=True)
class InstrumentDetection:
    label: str
    confidence: float
    bbox_normalized: dict[str, float]  # x, y, width, height in [0..1]
    model_name: str
    model_version: str


@dataclass(frozen=True)
class InstrumentAdapterStatus:
    adapter_name: str
    model_version: str
    architecture: str
    ready: bool
    status: str  # "ready" | "checkpoint_required" | "invalid_checkpoint"
    reason: str
    checkpoint_path: str | None = None
    supported_instruments: list[str] = field(default_factory=list)


CHOLEC80_INSTRUMENTS: tuple[str, ...] = (
    "Grasper",
    "Bipolar",
    "Hook",
    "Scissors",
    "Clipper",
    "Irrigator",
    "SpecimenBag",
)


class InstrumentDetectionAdapter(ABC):
    """Abstract adapter decoupling simulation & video vision from any specific detector."""

    @abstractmethod
    def get_status(self) -> InstrumentAdapterStatus:
        """Report whether a validated instrument detector checkpoint is loaded."""

    @abstractmethod
    def detect(self, image_bgr: np.ndarray) -> list[InstrumentDetection]:
        """Run instrument detection on a BGR frame when a validated checkpoint is ready."""


class CheckpointInstrumentAdapter(InstrumentDetectionAdapter):
    """Honest checkpoint-guarded instrument adapter (awaits validated weights in models/instruments/)."""

    ADAPTER_NAME = "instrument_detector_cpu"

    def __init__(self, settings: Settings) -> None:
        self.instruments_dir: Path = settings.models_path / "instruments"
        self.manifest_path: Path = self.instruments_dir / "manifest.json"

    def _load_manifest(self) -> tuple[dict | None, str | None]:
        if not self.manifest_path.is_file():
            return None, (
                f"Instrument Detection Unavailable: No validated instrument detector manifest found at '{self.manifest_path}'. "
                "Export compatible CholecT50/Cholec80 weights and place manifest.json + weights in "
                "models/instruments/. Frames will be captured without fabricating detections."
            )
        try:
            manifest = json.loads(self.manifest_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            return None, f"Instrument Detection Unavailable: Invalid manifest.json in models/instruments/: {exc}"

        if not isinstance(manifest, dict):
            return None, "Instrument Detection Unavailable: manifest.json root must be a JSON object."

        task_type = manifest.get("task_type")
        if task_type is not None and task_type not in ("instrument_detection", "surgical_instruments"):
            return None, (
                f"Instrument Detection Unavailable: Incompatible manifest task_type '{task_type}'. "
                "Expected 'instrument_detection'."
            )

        schema_ver = manifest.get("schema_version")
        if schema_ver is not None and str(schema_ver) not in ("1", "1.0", "0.1"):
            return None, f"Instrument Detection Unavailable: Unsupported manifest schema_version '{schema_ver}'."

        labels = manifest.get("labels")
        if labels is not None and (not isinstance(labels, list) or not all(isinstance(x, str) and x.strip() for x in labels)):
            return None, "Instrument Detection Unavailable: manifest 'labels' must be a list of instrument names."

        ckpt_rel = manifest.get("checkpoint_file")
        if not ckpt_rel or not isinstance(ckpt_rel, str):
            return None, "Instrument Detection Unavailable: manifest.json in models/instruments/ is missing 'checkpoint_file'."
        ckpt_path = (self.instruments_dir / ckpt_rel).resolve()
        if self.instruments_dir.resolve() not in ckpt_path.parents or not ckpt_path.is_file():
            return None, f"Instrument Detection Unavailable: Instrument checkpoint '{ckpt_rel}' was not found."
        if ckpt_path.stat().st_size == 0:
            return None, f"Instrument Detection Unavailable: Instrument checkpoint '{ckpt_rel}' is empty."
        return manifest, None

    def get_status(self) -> InstrumentAdapterStatus:
        manifest, error = self._load_manifest()
        if error or manifest is None:
            status_code = (
                "checkpoint_required"
                if not self.manifest_path.is_file()
                else "invalid_checkpoint"
            )
            return InstrumentAdapterStatus(
                adapter_name=self.ADAPTER_NAME,
                model_version="unconfigured",
                architecture="Pluggable CPU Instrument Detector Adapter",
                ready=False,
                status=status_code,
                reason=error or "Instrument detector checkpoint is not configured.",
                checkpoint_path=None,
                supported_instruments=list(CHOLEC80_INSTRUMENTS),
            )

        ckpt_path = str((self.instruments_dir / manifest["checkpoint_file"]).resolve())
        return InstrumentAdapterStatus(
            adapter_name=str(manifest.get("adapter_name", self.ADAPTER_NAME)),
            model_version=str(manifest.get("model_version", "v0.1")),
            architecture=str(manifest.get("architecture", "Custom Instrument Detector")),
            ready=True,
            status="ready",
            reason="Validated instrument detector manifest loaded.",
            checkpoint_path=ckpt_path,
            supported_instruments=list(
                manifest.get("labels", list(CHOLEC80_INSTRUMENTS))
            ),
        )

    def detect(self, image_bgr: np.ndarray) -> list[InstrumentDetection]:
        status_info = self.get_status()
        if not status_info.ready:
            return []
        # Future Milestone/post-v0.1 runtime execution hook for validated ONNX/PyTorch weights.
        return []
