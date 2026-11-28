"""EXP-013. Mevcut 16 karelik gömü önbelleği. Seçim onay kümesini görmez."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from research.experiments.exp010_temporal.train import load_embeddings
from research.experiments.phase23.protocol import (
    development_rows,
    fit_score,
    group_oof,
    groups_of,
    labels_of,
    load_assignment,
    metric_bundle,
    repo_root,
    subset,
)


def pack(embedding: np.ndarray, mode: str) -> np.ndarray:
    if mode == "mean":
        return embedding.mean(axis=1)
    if mode == "max":
        return embedding.max(axis=1)
    if mode == "mean_std":
        return np.concatenate([embedding.mean(axis=1), embedding.std(axis=1)], axis=1)
    if mode == "mean_delta":
        delta = np.abs(np.diff(embedding, axis=1)).mean(axis=1)
        return np.concatenate([embedding.mean(axis=1), delta], axis=1)
    raise ValueError(mode)


def main() -> None:
    root = repo_root()
    out = root / "research" / "results" / "EXP-013-EFFICIENTNET-OPT"
    if (out / "pool_results.json").exists():
        raise SystemExit(f"Sonuç korunuyor: {out}")
    out.mkdir(parents=True, exist_ok=True)
    assignment = load_assignment(root)
    train_rows, validation_rows = development_rows(root)
    selection = subset(train_rows, set(assignment["selection_groups"]))
    confirm = subset(train_rows, set(assignment["confirm_groups"]))
    cache = root / "research" / "datasets" / "embedding_cache" / "efficientnet_b0_16"
    rows = []
    for frames in (4, 8, 16):
        selection_x = load_embeddings(cache, selection, frames)
        confirm_x = load_embeddings(cache, confirm, frames)
        selection_y = labels_of(selection)
        for mode in ("mean", "max", "mean_std", "mean_delta"):
            packed = pack(selection_x, mode)
            _oof, mean_ba = group_oof(packed, selection_y, groups_of(selection))
            confirm_metrics = fit_score(packed, selection_y, pack(confirm_x, mode), labels_of(confirm))
            rows.append(
                {
                    "frames": frames,
                    "pooling": mode,
                    "selection_group_kfold_balanced_accuracy": mean_ba,
                    "confirm_once": confirm_metrics,
                    "features": int(packed.shape[1]),
                }
            )
            print(frames, mode, mean_ba, confirm_metrics["balanced_accuracy"], flush=True)
    ranked = sorted(rows, key=lambda item: item["selection_group_kfold_balanced_accuracy"], reverse=True)
    payload = {
        "protocol": assignment["protocol"],
        "cache": "efficientnet_b0_imagenet1k_v1 frozen, existing 16-frame cache",
        "selection_videos": len(selection),
        "confirm_videos": len(confirm),
        "results": rows,
        "selected_by_selection_cv": ranked[0],
        "validation_used_for_selection": False,
        "test_used": False,
        "note": "Onay metrikleri seçimden sonra bir kez yazıldı. Sıralamayı değiştirmez.",
    }
    (out / "pool_results.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print("selected", ranked[0]["frames"], ranked[0]["pooling"])


if __name__ == "__main__":
    main()
