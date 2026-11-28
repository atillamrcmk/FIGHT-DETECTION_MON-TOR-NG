"""EXP-020. Seçim OOF skorlarının kalibrasyonu. Eşikler önceden sabittir."""

from __future__ import annotations

import json

import numpy as np

from research.experiments.exp007_regularized.train import matrix
from research.experiments.exp010_temporal.train import load_embeddings
from research.experiments.phase23.protocol import (
    development_rows,
    group_oof,
    groups_of,
    labels_of,
    load_assignment,
    metric_bundle,
    repo_root,
    subset,
)

REVIEW_LOW = 0.35
REVIEW_HIGH = 0.65


def reliability(labels: np.ndarray, scores: np.ndarray, bins: int = 10) -> dict:
    edges = np.linspace(0.0, 1.0, bins + 1)
    rows = []
    error = 0.0
    for index in range(bins):
        if index == bins - 1:
            mask = (scores >= edges[index]) & (scores <= edges[index + 1])
        else:
            mask = (scores >= edges[index]) & (scores < edges[index + 1])
        count = int(mask.sum())
        if count == 0:
            continue
        confidence = float(scores[mask].mean())
        observed = float(labels[mask].mean())
        error += (count / len(scores)) * abs(observed - confidence)
        rows.append({"bin_low": float(edges[index]), "count": count, "confidence": confidence, "observed_rate": observed})
    return {"ece": error, "bins": rows}


def selective(labels: np.ndarray, scores: np.ndarray) -> dict:
    uncertain = (scores >= REVIEW_LOW) & (scores < REVIEW_HIGH)
    kept = ~uncertain
    decided = metric_bundle(labels[kept], scores[kept]) if kept.any() else None
    return {
        "rule": "score in [0.35, 0.65) is REVIEW_REQUIRED; otherwise the 0.5 threshold decides",
        "coverage": float(kept.mean()),
        "review_rate": float(uncertain.mean()),
        "decided": decided,
        "review_count": int(uncertain.sum()),
    }


def main() -> None:
    root = repo_root()
    out = root / "research" / "results" / "EXP-020-CALIBRATION"
    if (out / "calibration_results.json").exists():
        raise SystemExit(f"Sonuç korunuyor: {out}")
    out.mkdir(parents=True, exist_ok=True)
    assignment = load_assignment(root)
    train_rows, _validation = development_rows(root)
    selection = subset(train_rows, set(assignment["selection_groups"]))
    source = root / "research" / "results" / "EXP-001-FROZEN-BASELINE" / "frame_metrics"
    _names, pose, labels, groups = matrix(source, selection)
    cache = root / "research" / "datasets" / "embedding_cache" / "efficientnet_b0_16"
    rgb = load_embeddings(cache, selection, 8).mean(axis=1)
    pose_oof, pose_ba = group_oof(pose, labels, groups)
    rgb_oof, rgb_ba = group_oof(rgb, labels_of(selection), groups_of(selection))
    payload = {
        "thresholds_predeclared": {"review_low": REVIEW_LOW, "review_high": REVIEW_HIGH},
        "pose_oof": {"selection_ba": pose_ba, "metrics": metric_bundle(labels, pose_oof), "reliability": reliability(labels, pose_oof), "selective": selective(labels, pose_oof)},
        "rgb8_mean_oof": {
            "selection_ba": rgb_ba,
            "metrics": metric_bundle(labels_of(selection), rgb_oof),
            "reliability": reliability(labels_of(selection), rgb_oof),
            "selective": selective(labels_of(selection), rgb_oof),
        },
        "note": "Skorlar kalibre edilmemiş lojistik olasılıklarıdır. Olay olasılığı olarak sunulmaz. REVIEW_REQUIRED insan incelemesi ister.",
        "test_used": False,
    }
    (out / "calibration_results.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print("ece pose", payload["pose_oof"]["reliability"]["ece"], "rgb", payload["rgb8_mean_oof"]["reliability"]["ece"])


if __name__ == "__main__":
    main()
