"""EXP-018 kare atma. Önbellekteki gömüler. Yeni olay üretmez."""

from __future__ import annotations

import json

import numpy as np

from research.experiments.exp013_efficientnet.pool import pack
from research.experiments.phase23.protocol import (
    development_rows,
    fit_score,
    labels_of,
    load_assignment,
    repo_root,
    subset,
)


def take(cache, rows, keep: int) -> np.ndarray:
    arrays = []
    for row in rows:
        embedding = np.load(cache / f"{row['sample_id']}.npz")["embedding"]
        indexes = [int(round(i * (len(embedding) - 1) / (keep - 1))) for i in range(keep)]
        arrays.append(embedding[indexes])
    return pack(np.stack(arrays), "mean_std")


def main() -> None:
    root = repo_root()
    out = root / "research" / "results" / "EXP-018-ROBUSTNESS"
    if (out / "frame_drop.json").exists():
        raise SystemExit(f"Sonuç korunuyor: {out}")
    out.mkdir(parents=True, exist_ok=True)
    assignment = load_assignment(root)
    train_rows, _validation = development_rows(root)
    selection = subset(train_rows, set(assignment["selection_groups"]))
    confirm = subset(train_rows, set(assignment["confirm_groups"]))
    cache = root / "research" / "datasets" / "embedding_cache" / "efficientnet_b0_16"
    clean = fit_score(take(cache, selection, 16), labels_of(selection), take(cache, confirm, 16), labels_of(confirm))
    conditions = {"clean_16": clean}
    for keep in (8, 4):
        conditions[f"keep_{keep}_of_16"] = fit_score(
            take(cache, selection, 16),
            labels_of(selection),
            take(cache, confirm, keep),
            labels_of(confirm),
        )
    payload = {
        "model": "efficientnet_b0 mean_std logistic fit on selection, 16-frame training features",
        "evaluation": "confirm groups only",
        "incident_groups": len(set(row["incident_group_id"] for row in confirm)),
        "videos": len(confirm),
        "conditions": conditions,
        "note": "Fewer frames are a degradation of the same incidents, not new incidents.",
        "test_used": False,
    }
    (out / "frame_drop.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print({key: value["balanced_accuracy"] for key, value in conditions.items()})


if __name__ == "__main__":
    main()
