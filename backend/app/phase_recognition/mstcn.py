"""CPU-compatible PyTorch MS-TCN baseline for surgical phase recognition."""

from __future__ import annotations

import torch
import torch.nn as nn
import torch.nn.functional as F
from torchvision.models import mobilenet_v3_small


class DilatedResidualLayer(nn.Module):
    """Single 1D dilated residual block for temporal sequence modeling."""

    def __init__(self, dilation: int, in_channels: int, out_channels: int) -> None:
        super().__init__()
        self.conv_dilated = nn.Conv1d(
            in_channels,
            out_channels,
            kernel_size=3,
            padding=dilation,
            dilation=dilation,
        )
        self.conv_1x1 = nn.Conv1d(out_channels, out_channels, kernel_size=1)
        self.dropout = nn.Dropout(p=0.2)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        out = F.relu(self.conv_dilated(x))
        out = self.conv_1x1(out)
        out = self.dropout(out)
        return x + out


class SingleStageTCN(nn.Module):
    """Single temporal convolutional refinement stage."""

    def __init__(
        self, num_layers: int, num_f_maps: int, dim: int, num_classes: int
    ) -> None:
        super().__init__()
        self.conv_in = nn.Conv1d(dim, num_f_maps, kernel_size=1)
        self.layers = nn.ModuleList(
            [
                DilatedResidualLayer(2**i, num_f_maps, num_f_maps)
                for i in range(num_layers)
            ]
        )
        self.conv_out = nn.Conv1d(num_f_maps, num_classes, kernel_size=1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        out = self.conv_in(x)
        for layer in self.layers:
            out = layer(out)
        return self.conv_out(out)


class MSTCNTemporalHead(nn.Module):
    """Multi-Stage Temporal Convolutional Network operating on frame feature sequences."""

    def __init__(
        self,
        num_stages: int = 2,
        num_layers: int = 4,
        num_f_maps: int = 64,
        feature_dim: int = 576,
        num_classes: int = 7,
    ) -> None:
        super().__init__()
        self.stage1 = SingleStageTCN(num_layers, num_f_maps, feature_dim, num_classes)
        self.stages = nn.ModuleList(
            [
                SingleStageTCN(num_layers, num_f_maps, num_classes, num_classes)
                for _ in range(num_stages - 1)
            ]
        )

    def forward(self, x: torch.Tensor) -> list[torch.Tensor]:
        """Accepts tensor (B, feature_dim, T) and returns per-stage logits [(B, C, T)]."""
        out = self.stage1(x)
        outputs = [out]
        for stage in self.stages:
            out = stage(F.softmax(out, dim=1))
            outputs.append(out)
        return outputs


class MobileNetV3FrameEncoder(nn.Module):
    """Lightweight CPU-friendly 576-D frame encoder using MobileNetV3-Small."""

    def __init__(self) -> None:
        super().__init__()
        backbone = mobilenet_v3_small(weights=None)
        self.features = backbone.features
        self.avgpool = backbone.avgpool
        self.out_dim = 576

    def forward(self, images: torch.Tensor) -> torch.Tensor:
        """Accepts (N, 3, H, W) tensor and returns (N, 576) pooled embeddings."""
        feats = self.features(images)
        pooled = self.avgpool(feats)
        return torch.flatten(pooled, 1)


class MSTCNPhasePipeline(nn.Module):
    """Combined frame encoder + MS-TCN temporal head for end-to-end CPU inference."""

    def __init__(
        self,
        num_stages: int = 2,
        num_layers: int = 4,
        num_f_maps: int = 64,
        num_classes: int = 7,
    ) -> None:
        super().__init__()
        self.encoder = MobileNetV3FrameEncoder()
        self.temporal = MSTCNTemporalHead(
            num_stages=num_stages,
            num_layers=num_layers,
            num_f_maps=num_f_maps,
            feature_dim=self.encoder.out_dim,
            num_classes=num_classes,
        )

    def forward(self, frames: torch.Tensor) -> torch.Tensor:
        """Accepts (T, 3, H, W) frame batch and returns final logits (T, num_classes)."""
        embeddings = self.encoder(frames)  # (T, 576)
        seq = embeddings.transpose(0, 1).unsqueeze(0)  # (1, 576, T)
        stage_outputs = self.temporal(seq)
        final_logits = stage_outputs[-1].squeeze(0).transpose(0, 1)  # (T, C)
        return final_logits
