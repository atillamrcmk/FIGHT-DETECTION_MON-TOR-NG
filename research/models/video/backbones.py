"""Üç video omurgası ve mevcut R3D-18 karşılaştırması.

Kinetics ağırlığı şiddet tespiti ağırlığı değildir. Başlık kimliği 400 sınıftır.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import torch
from torch import nn


@dataclass
class BackboneSpec:
    model_id: str
    weight_id: str
    weight_domain: str
    license_name: str
    frames: int
    side: int
    mean: tuple[float, float, float]
    std: tuple[float, float, float]
    parameters: int
    reproduction: str


def _imagenet_stats() -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    return (0.43216, 0.394666, 0.37645), (0.22803, 0.22145, 0.216989)


def _tensor(frames: list[np.ndarray], side: int, mean, std) -> torch.Tensor:
    import cv2

    resized = [cv2.resize(frame, (side, side), interpolation=cv2.INTER_AREA) for frame in frames]
    array = np.stack(resized).astype(np.float32) / 255.0
    tensor = torch.from_numpy(array).permute(3, 0, 1, 2)
    mean_t = torch.tensor(mean, dtype=tensor.dtype).view(3, 1, 1, 1)
    std_t = torch.tensor(std, dtype=tensor.dtype).view(3, 1, 1, 1)
    return (tensor - mean_t) / std_t


class FeatureModel(nn.Module):
    def __init__(self, body: nn.Module, pool: bool) -> None:
        super().__init__()
        self.body = body
        self.pool = pool

    def forward(self, clip: torch.Tensor) -> torch.Tensor:
        features = self.body(clip)
        if features.ndim == 5 and self.pool:
            features = features.mean(dim=(2, 3, 4))
        elif features.ndim == 2:
            return features
        return features.flatten(1)


def load_torchvision(model_id: str, device: torch.device) -> tuple[nn.Module, BackboneSpec]:
    from torchvision.models.video import R2Plus1D_18_Weights, R3D_18_Weights, r2plus1d_18, r3d_18

    mean, std = _imagenet_stats()
    if model_id == "r3d_18":
        weights = R3D_18_Weights.KINETICS400_V1
        model = r3d_18(weights=weights)
        model.fc = nn.Identity()
    elif model_id == "r2plus1d_18":
        weights = R2Plus1D_18_Weights.KINETICS400_V1
        model = r2plus1d_18(weights=weights)
        model.fc = nn.Identity()
    else:
        raise ValueError(model_id)
    model = model.to(device).eval()
    for parameter in model.parameters():
        parameter.requires_grad_(False)
    spec = BackboneSpec(
        model_id=model_id,
        weight_id=str(weights),
        weight_domain="kinetics400_action_recognition",
        license_name="BSD-3-Clause",
        frames=16,
        side=112,
        mean=mean,
        std=std,
        parameters=int(sum(item.numel() for item in model.parameters())),
        reproduction="PRETRAINED_MODEL_EVALUATION",
    )
    return model, spec


def load_x3d(device: torch.device) -> tuple[nn.Module, BackboneSpec]:
    from pytorchvideo.models.hub import x3d_m

    model = x3d_m(pretrained=True)
    # Son blok 400 sınıflı Kinetics başlığıdır. Özellik ondan önceki haritadadır.
    body = nn.Sequential(*list(model.blocks.children())[:-1])
    feature_model = FeatureModel(body, pool=True).to(device).eval()
    for parameter in feature_model.parameters():
        parameter.requires_grad_(False)
    spec = BackboneSpec(
        model_id="x3d_m",
        weight_id="pytorchvideo.models.hub.x3d_m Kinetics checkpoint",
        weight_domain="kinetics400_action_recognition",
        license_name="Apache-2.0",
        frames=16,
        side=224,
        mean=(0.45, 0.45, 0.45),
        std=(0.225, 0.225, 0.225),
        parameters=int(sum(item.numel() for item in feature_model.parameters())),
        reproduction="PRETRAINED_MODEL_EVALUATION",
    )
    return feature_model, spec


class _SlowFastFeatures(nn.Module):
    def __init__(self, blocks: list[nn.Module]) -> None:
        super().__init__()
        self.blocks = nn.ModuleList(blocks)

    def forward(self, clip: torch.Tensor) -> torch.Tensor:
        value: torch.Tensor | list[torch.Tensor] = [clip[:, :, ::4, :, :], clip]
        for block in self.blocks:
            value = block(value)
        if not isinstance(value, torch.Tensor):
            raise RuntimeError("SlowFast özellik tensörü üretilmedi.")
        return value.flatten(1)


def load_slowfast(device: torch.device) -> tuple[nn.Module, BackboneSpec]:
    from pytorchvideo.models.hub import slowfast_r50

    model = slowfast_r50(pretrained=True)
    feature_model = _SlowFastFeatures(list(model.blocks.children())[:-1]).to(device).eval()
    for parameter in feature_model.parameters():
        parameter.requires_grad_(False)
    spec = BackboneSpec(
        model_id="slowfast_r50",
        weight_id="pytorchvideo.models.hub.slowfast_r50 Kinetics checkpoint",
        weight_domain="kinetics400_action_recognition",
        license_name="Apache-2.0",
        frames=32,
        side=224,
        mean=(0.45, 0.45, 0.45),
        std=(0.225, 0.225, 0.225),
        parameters=int(sum(item.numel() for item in feature_model.parameters())),
        reproduction="PRETRAINED_MODEL_EVALUATION",
    )
    return feature_model, spec


def embed_timed(model: nn.Module, spec: BackboneSpec, frames: list[np.ndarray], device: torch.device) -> tuple[np.ndarray, dict]:
    import time

    started = time.perf_counter()
    clip = _tensor(frames, spec.side, spec.mean, spec.std).unsqueeze(0)
    prepared = time.perf_counter()
    clip = clip.to(device)
    if device.type == "cuda":
        torch.cuda.synchronize()
    transferred = time.perf_counter()
    with torch.no_grad():
        features = model(clip)
    if device.type == "cuda":
        torch.cuda.synchronize()
    finished = time.perf_counter()
    vector = features.squeeze(0).detach().cpu().numpy().astype(np.float32)
    return vector, {
        "preprocess_seconds": prepared - started,
        "transfer_seconds": transferred - prepared,
        "inference_seconds": finished - transferred,
    }


def embed(model: nn.Module, spec: BackboneSpec, frames: list[np.ndarray], device: torch.device) -> np.ndarray:
    vector, _timing = embed_timed(model, spec, frames, device)
    return vector
