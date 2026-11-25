"""Checkpoint-backed CPU PyTorch MS-TCN phase recognition adapter."""

from __future__ import annotations

import json
from pathlib import Path
import time
from typing import Sequence

from PIL import Image
import torch
from torchvision import transforms

from app.core.config import Settings
from app.phase_recognition.base import (
    FramePhasePrediction,
    FrameSampleInput,
    PhaseAdapterStatus,
    PhaseInferenceResult,
    PhaseRecognitionAdapter,
    aggregate_frame_predictions_to_segments,
)
from app.phase_recognition.mstcn import MSTCNPhasePipeline
from app.phase_recognition.taxonomy import CHOLEC80_PHASES, PHASE_BY_ID


class PhaseCheckpointNotReadyError(RuntimeError):
    """Raised when no validated phase recognition checkpoint is installed."""


class MSTCNCheckpointAdapter(PhaseRecognitionAdapter):
    """Runs CPU inference with a validated MS-TCN checkpoint + manifest.json."""

    ADAPTER_NAME = "mstcn_mobilenetv3_cpu"
    DEFAULT_INPUT_SIZE = 224

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.phase_dir = settings.models_phase_dir
        self.manifest_path = self.phase_dir / "manifest.json"
        self._transform = transforms.Compose(
            [
                transforms.Resize((self.DEFAULT_INPUT_SIZE, self.DEFAULT_INPUT_SIZE)),
                transforms.ToTensor(),
                transforms.Normalize(
                    mean=[0.485, 0.456, 0.406],
                    std=[0.229, 0.224, 0.225],
                ),
            ]
        )

    def _load_manifest(self) -> tuple[dict | None, str | None]:
        if not self.manifest_path.is_file():
            return None, (
                f"No validated phase model manifest found at '{self.manifest_path}'. "
                "Train or export a compatible Cholec80 MS-TCN checkpoint on Google Colab/Kaggle "
                "and place manifest.json + weights (.pt) in models/phase/."
            )
        try:
            manifest = json.loads(self.manifest_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            return None, f"Invalid manifest.json in models/phase/: {exc}"

        ckpt_rel = manifest.get("checkpoint_file")
        if not ckpt_rel:
            return None, "manifest.json is missing required 'checkpoint_file' field."
        ckpt_path = (self.phase_dir / ckpt_rel).resolve()
        if self.phase_dir.resolve() not in ckpt_path.parents or not ckpt_path.is_file():
            return None, f"Checkpoint file '{ckpt_rel}' listed in manifest.json was not found."
        return manifest, None

    def get_status(self) -> PhaseAdapterStatus:
        manifest, error = self._load_manifest()
        supported = [p.id for p in CHOLEC80_PHASES]
        if error or manifest is None:
            status_code = (
                "checkpoint_required"
                if not self.manifest_path.is_file()
                else "invalid_checkpoint"
            )
            return PhaseAdapterStatus(
                adapter_name=self.ADAPTER_NAME,
                model_version="unconfigured",
                architecture="MobileNetV3-Small + MS-TCN (CPU PyTorch)",
                ready=False,
                status=status_code,
                reason=error or "Phase checkpoint is not configured.",
                checkpoint_path=None,
                supported_phases=supported,
            )

        ckpt_path = str((self.phase_dir / manifest["checkpoint_file"]).resolve())
        return PhaseAdapterStatus(
            adapter_name=manifest.get("adapter_name", self.ADAPTER_NAME),
            model_version=str(manifest.get("model_version", "v0.1")),
            architecture=str(
                manifest.get("architecture", "MobileNetV3-Small + MS-TCN (CPU PyTorch)")
            ),
            ready=True,
            status="ready",
            reason="Validated phase recognition checkpoint loaded.",
            checkpoint_path=ckpt_path,
            procedure_scope=str(
                manifest.get("procedure_scope", "laparoscopic_cholecystectomy")
            ),
            supported_phases=list(manifest.get("labels", supported)),
        )

    def predict(
        self,
        frames: Sequence[FrameSampleInput],
        video_duration_seconds: float | None = None,
        confidence_threshold: float = 0.60,
    ) -> PhaseInferenceResult:
        status_info = self.get_status()
        if not status_info.ready or not status_info.checkpoint_path:
            raise PhaseCheckpointNotReadyError(status_info.reason)

        if not frames:
            return PhaseInferenceResult(
                model_name=status_info.adapter_name,
                model_version=status_info.model_version,
                device="cpu",
                latency_ms=0.0,
                frame_predictions=[],
                segments=[],
            )

        manifest, _ = self._load_manifest()
        assert manifest is not None
        labels: list[str] = list(manifest.get("labels", [p.id for p in CHOLEC80_PHASES]))
        num_stages = int(manifest.get("num_stages", 2))
        num_layers = int(manifest.get("num_layers", 4))
        num_f_maps = int(manifest.get("num_f_maps", 64))

        start_time = time.perf_counter()
        device = torch.device("cpu")

        model = MSTCNPhasePipeline(
            num_stages=num_stages,
            num_layers=num_layers,
            num_f_maps=num_f_maps,
            num_classes=len(labels),
        ).to(device)

        checkpoint = torch.load(
            status_info.checkpoint_path,
            map_location=device,
            weights_only=True,
        )
        state_dict = (
            checkpoint["model_state_dict"]
            if isinstance(checkpoint, dict) and "model_state_dict" in checkpoint
            else checkpoint
        )
        model.load_state_dict(state_dict, strict=True)
        model.eval()

        ordered_frames = sorted(
            frames, key=lambda f: (f.timestamp_seconds, f.frame_index)
        )
        tensors: list[torch.Tensor] = []
        for frame in ordered_frames:
            with Image.open(frame.image_path) as img:
                rgb = img.convert("RGB")
                tensors.append(self._transform(rgb))

        batch = torch.stack(tensors, dim=0).to(device)  # (T, 3, 224, 224)
        with torch.no_grad():
            logits = model(batch)  # (T, C)
            probs = torch.softmax(logits, dim=-1)
            confidences, pred_indices = torch.max(probs, dim=-1)

        frame_preds: list[FramePhasePrediction] = []
        for frame, conf, cls_idx in zip(
            ordered_frames, confidences.tolist(), pred_indices.tolist()
        ):
            label = labels[cls_idx] if cls_idx < len(labels) else f"phase_{cls_idx}"
            frame_preds.append(
                FramePhasePrediction(
                    frame_id=frame.frame_id,
                    frame_index=frame.frame_index,
                    timestamp_seconds=frame.timestamp_seconds,
                    phase_label=label,
                    confidence=round(float(conf), 4),
                )
            )

        display_names = {p.id: p.display_name for p in PHASE_BY_ID.values()}
        segments = aggregate_frame_predictions_to_segments(
            predictions=frame_preds,
            display_names=display_names,
            video_duration_seconds=video_duration_seconds,
            confidence_threshold=confidence_threshold,
        )
        elapsed_ms = round((time.perf_counter() - start_time) * 1000.0, 2)

        return PhaseInferenceResult(
            model_name=status_info.adapter_name,
            model_version=status_info.model_version,
            device="cpu",
            latency_ms=elapsed_ms,
            frame_predictions=frame_preds,
            segments=segments,
        )
