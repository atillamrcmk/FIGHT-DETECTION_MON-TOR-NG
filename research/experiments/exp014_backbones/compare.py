"""EXP-014. Aynı 16 kare ve mean+std protokolü. Sıralama seçim katlarındadır."""

from __future__ import annotations

import json

import numpy as np

from research.experiments.exp013_efficientnet.pool import pack
from research.experiments.exp010_temporal.train import load_embeddings
from research.experiments.phase23.protocol import (
    development_rows,
    fit_score,
    group_oof,
    groups_of,
    labels_of,
    load_assignment,
    repo_root,
    subset,
)


def main() -> None:
    root = repo_root()
    out = root / "research" / "results" / "EXP-014-BACKBONES"
    if (out / "backbone_results.json").exists():
        raise SystemExit(f"Sonuç korunuyor: {out}")
    assignment = load_assignment(root)
    train_rows, _validation = development_rows(root)
    selection = subset(train_rows, set(assignment["selection_groups"]))
    confirm = subset(train_rows, set(assignment["confirm_groups"]))
    caches = {
        "efficientnet_b0": root / "research" / "datasets" / "embedding_cache" / "efficientnet_b0_16",
        "mobilenet_v3_large": root / "research" / "datasets" / "embedding_cache" / "mobilenet_v3_large_16",
        "resnet18": root / "research" / "datasets" / "embedding_cache" / "resnet18_16",
    }
    rows = []
    for name, cache in caches.items():
        if not (cache / f"{selection[0]['sample_id']}.npz").exists():
            raise SystemExit(f"Önbellek yok: {cache}")
        selection_x = pack(load_embeddings(cache, selection, 16), "mean_std")
        _oof, mean_ba = group_oof(selection_x, labels_of(selection), groups_of(selection))
        rows.append({"backbone": name, "frames": 16, "pooling": "mean_std", "selection_group_kfold_balanced_accuracy": mean_ba, "features": int(selection_x.shape[1])})
        print(name, mean_ba, flush=True)
    extra = root / "research" / "datasets" / "embedding_cache" / "efficientnet_b0_32"
    if (extra / f"{selection[0]['sample_id']}.npz").exists():
        selection_x = pack(load_embeddings(extra, selection, 32), "mean_std")
        _oof, mean_ba = group_oof(selection_x, labels_of(selection), groups_of(selection))
        rows.append(
            {
                "backbone": "efficientnet_b0",
                "frames": 32,
                "pooling": "mean_std",
                "selection_group_kfold_balanced_accuracy": mean_ba,
                "features": int(selection_x.shape[1]),
                "confirm": "not scored; the confirm groups were already opened by EXP-013",
            }
        )
        print("efficientnet32", mean_ba, flush=True)
    ranked = sorted(rows, key=lambda item: item["selection_group_kfold_balanced_accuracy"], reverse=True)
    winner = ranked[0]
    cache = caches[winner["backbone"]] if winner["frames"] == 16 else extra
    confirm_metrics = fit_score(
        pack(load_embeddings(cache, selection, winner["frames"]), "mean_std"),
        labels_of(selection),
        pack(load_embeddings(cache, confirm, winner["frames"]), "mean_std"),
        labels_of(confirm),
    )
    out.mkdir(parents=True, exist_ok=True)
    payload = {
        "protocol": "16-frame mean and standard deviation. Selection GroupKFold chooses. Confirm is a second look at the groups opened in EXP-013.",
        "results": rows,
        "selected_by_selection_cv": winner,
        "confirm_second_look": confirm_metrics,
        "test_used": False,
    }
    (out / "backbone_results.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print("selected", winner["backbone"], winner["frames"])


if __name__ == "__main__":
    main()
