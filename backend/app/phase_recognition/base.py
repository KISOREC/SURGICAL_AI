"""Model-independent interface and shared types for surgical phase recognition."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Sequence


@dataclass(frozen=True)
class FrameSampleInput:
    frame_id: str
    frame_index: int
    timestamp_seconds: float
    image_path: Path


@dataclass(frozen=True)
class FramePhasePrediction:
    frame_id: str
    frame_index: int
    timestamp_seconds: float
    phase_label: str
    confidence: float


@dataclass(frozen=True)
class PhaseSegmentResult:
    phase_label: str
    display_name: str
    start_timestamp: float
    end_timestamp: float
    duration_seconds: float
    confidence: float
    frame_count: int
    uncertainty_flagged: bool
    evidence: dict[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class PhaseAdapterStatus:
    adapter_name: str
    model_version: str
    architecture: str
    ready: bool
    status: str  # "ready" | "checkpoint_required" | "invalid_checkpoint"
    reason: str
    checkpoint_path: str | None = None
    procedure_scope: str = "laparoscopic_cholecystectomy"
    supported_phases: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class PhaseInferenceResult:
    model_name: str
    model_version: str
    device: str
    latency_ms: float
    frame_predictions: list[FramePhasePrediction]
    segments: list[PhaseSegmentResult]


def aggregate_frame_predictions_to_segments(
    predictions: Sequence[FramePhasePrediction],
    display_names: dict[str, str],
    video_duration_seconds: float | None = None,
    confidence_threshold: float = 0.60,
) -> list[PhaseSegmentResult]:
    """Group contiguous frame-level predictions into educational phase segments."""
    if not predictions:
        return []

    ordered = sorted(predictions, key=lambda p: (p.timestamp_seconds, p.frame_index))
    groups: list[list[FramePhasePrediction]] = []
    for pred in ordered:
        if not groups or groups[-1][-1].phase_label != pred.phase_label:
            groups.append([pred])
        else:
            groups[-1].append(pred)

    segments: list[PhaseSegmentResult] = []
    for idx, group in enumerate(groups):
        start_ts = group[0].timestamp_seconds
        if idx + 1 < len(groups):
            end_ts = groups[idx + 1][0].timestamp_seconds
        elif video_duration_seconds and video_duration_seconds > group[-1].timestamp_seconds:
            end_ts = video_duration_seconds
        else:
            end_ts = group[-1].timestamp_seconds

        mean_conf = round(sum(p.confidence for p in group) / len(group), 4)
        label = group[0].phase_label
        segments.append(
            PhaseSegmentResult(
                phase_label=label,
                display_name=display_names.get(label, label),
                start_timestamp=round(start_ts, 3),
                end_timestamp=round(end_ts, 3),
                duration_seconds=round(max(0.0, end_ts - start_ts), 3),
                confidence=mean_conf,
                frame_count=len(group),
                uncertainty_flagged=mean_conf < confidence_threshold,
                evidence={
                    "frame_indices": [p.frame_index for p in group],
                    "min_confidence": round(min(p.confidence for p in group), 4),
                    "max_confidence": round(max(p.confidence for p in group), 4),
                },
            )
        )
    return segments


class PhaseRecognitionAdapter(ABC):
    """Abstract adapter decoupling Surgical AI from any specific ML framework or model."""

    @abstractmethod
    def get_status(self) -> PhaseAdapterStatus:
        """Report readiness, checkpoint availability, and supported phases."""

    @abstractmethod
    def predict(
        self,
        frames: Sequence[FrameSampleInput],
        video_duration_seconds: float | None = None,
        confidence_threshold: float = 0.60,
    ) -> PhaseInferenceResult:
        """Run temporal phase inference over extracted timestamped frames."""
