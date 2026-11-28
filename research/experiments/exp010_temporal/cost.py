"""Aynı makinede kısa maliyet ölçümü. Test videosu yok."""

from __future__ import annotations

import json
import time
from pathlib import Path

import joblib
import numpy as np
import torch
from sklearn.linear_model import LogisticRegression
from torchvision.models import EfficientNet_B0_Weights, efficientnet_b0

from research.experiments.exp002_threshold.search import load_split
from research.experiments.exp007_regularized.train import matrix
from research.experiments.exp010_temporal.train import load_embeddings


def main() -> None:
    root = Path(__file__).resolve().parents[3]
    source = root / "research" / "results" / "EXP-001-FROZEN-BASELINE"
    train_rows = load_split(source / "train_predictions.csv")
    val_rows = load_split(source / "validation_predictions.csv")
    names, train_x, train_y, _groups = matrix(source / "frame_metrics", train_rows)
    _, val_x, _val_y, _val_groups = matrix(source / "frame_metrics", val_rows, names)
    frozen_path = root / "research" / "results" / "EXP-003-CLASSICAL" / "hist_gradient_boosting.joblib"
    frozen = joblib.load(frozen_path)
    started = time.perf_counter()
    for _ in range(20):
        frozen.predict_proba(val_x)
    hgb_seconds = (time.perf_counter() - started) / 20.0
    cache = root / "research" / "datasets" / "embedding_cache" / "efficientnet_b0_16"
    train_embed = load_embeddings(cache, train_rows, 8)
    val_embed = load_embeddings(cache, val_rows, 8)
    rgb = LogisticRegression(max_iter=400, class_weight="balanced", random_state=42)
    rgb.fit(train_embed.mean(axis=1), train_y)
    started = time.perf_counter()
    for _ in range(20):
        rgb.predict_proba(val_embed.mean(axis=1))
    rgb_seconds = (time.perf_counter() - started) / 20.0
    weights = EfficientNet_B0_Weights.IMAGENET1K_V1
    model = efficientnet_b0(weights=weights).to("cuda").eval()
    transform = weights.transforms()
    sample = np.load(cache / f"{val_rows[0]['sample_id']}.npz")["embedding"]
    dummy = torch.zeros(16, 3, 224, 224, device="cuda")
    torch.cuda.reset_peak_memory_stats()
    with torch.no_grad():
        for _ in range(5):
            model(dummy)
        torch.cuda.synchronize()
        started = time.perf_counter()
        repeats = 20
        for _ in range(repeats):
            model(dummy)
        torch.cuda.synchronize()
    forward = (time.perf_counter() - started) / repeats
    payload = {
        "machine": "local RTX 3060 Laptop, measurement in this process",
        "frozen_hgb_bytes": frozen_path.stat().st_size,
        "frozen_hgb_iterations": int(frozen.n_iter_),
        "frozen_hgb_features": int(frozen.n_features_in_),
        "hgb_predict_proba_seconds_for_70_validation_videos": hgb_seconds,
        "rgb_logistic_predict_proba_seconds_for_70_validation_videos": rgb_seconds,
        "rgb_logistic_parameters": 1281,
        "efficientnet_b0_parameters": int(sum(p.numel() for p in model.parameters())),
        "efficientnet_forward_seconds_for_16_frames": forward,
        "efficientnet_frames_per_second": 16.0 / forward,
        "peak_vram_bytes": int(torch.cuda.max_memory_allocated()),
        "embedding_dim": int(sample.shape[1]),
        "cached_videos": 280,
        "transform": str(transform),
        "test_used": False,
    }
    out = root / "research" / "results" / "EXP-010-TEMPORAL-RGB" / "cost.json"
    out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
