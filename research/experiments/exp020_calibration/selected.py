"""Seçilen 16 kare mean+std başlığının OOF kalibrasyonu."""

from __future__ import annotations

import json

from research.experiments.exp013_efficientnet.pool import pack
from research.experiments.exp010_temporal.train import load_embeddings
from research.experiments.exp020_calibration.run import reliability, selective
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


def main() -> None:
    root = repo_root()
    out = root / "research" / "results" / "EXP-020-CALIBRATION" / "selected_head.json"
    if out.exists():
        raise SystemExit(f"Sonuç korunuyor: {out}")
    assignment = load_assignment(root)
    train_rows, _validation = development_rows(root)
    selection = subset(train_rows, set(assignment["selection_groups"]))
    labels = labels_of(selection)
    cache = root / "research" / "datasets" / "embedding_cache" / "efficientnet_b0_16"
    values = pack(load_embeddings(cache, selection, 16), "mean_std")
    scores, mean_ba = group_oof(values, labels, groups_of(selection))
    payload = {
        "model": "efficientnet_b0 16-frame mean_std",
        "selection_ba": mean_ba,
        "metrics": metric_bundle(labels, scores),
        "reliability": reliability(labels, scores),
        "selective": selective(labels, scores),
        "test_used": False,
    }
    out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(mean_ba, payload["metrics"]["brier"], payload["reliability"]["ece"], payload["selective"]["coverage"])


if __name__ == "__main__":
    main()
