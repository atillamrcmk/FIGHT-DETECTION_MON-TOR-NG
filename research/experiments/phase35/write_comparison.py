"""FAZ 31–37 karşılaştırma tablosunu ölçülmüş JSON dosyalarından yazar."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from research.experiments.phase23.protocol import repo_root


def row(experiment, layer, method, source, metrics, videos="", groups="", adopted=""):
    return {
        "experiment": experiment,
        "layer": layer,
        "method": method,
        "videos": videos if videos != "" else metrics.get("evaluated", ""),
        "groups": groups,
        "balanced_accuracy": metrics.get("balanced_accuracy", metrics.get("selection_pooled_balanced_accuracy", "")),
        "f1": metrics.get("f1", ""),
        "precision": metrics.get("precision", ""),
        "recall": metrics.get("recall", ""),
        "specificity": metrics.get("specificity", ""),
        "mcc": metrics.get("mcc", ""),
        "roc_auc": metrics.get("roc_auc", ""),
        "pr_auc": metrics.get("pr_auc", ""),
        "brier": metrics.get("brier", ""),
        "ece": metrics.get("ece", ""),
        "fold_mean_balanced_accuracy": metrics.get("fold_mean_balanced_accuracy", metrics.get("selection_fold_mean_balanced_accuracy", "")),
        "adopted_for_registry": adopted,
        "source": source,
    }


def main() -> None:
    root = repo_root()
    results = root / "research" / "results"
    rows = []
    final = json.loads((results / "FINAL-TEST" / "method_metrics.json").read_text(encoding="utf-8"))
    for name, payload in final["methods"].items():
        rows.append(row("FAZ20", "airtlab_sealed_test", name, "research/results/FINAL-TEST/method_metrics.json", payload, groups=35, adopted="frozen_hgb" if name == "hist_gradient_boosting" else "reference"))
    confirm = json.loads((results / "EXP-017-FUSION" / "fusion_confirm_once.json").read_text(encoding="utf-8"))
    rows.append(row("FAZ23", "development_confirm", confirm["method"], "research/results/EXP-017-FUSION/fusion_confirm_once.json", confirm["confirm_once"], videos=42, groups=21, adopted="prior_candidate"))
    rows.append(row("FAZ23", "development_confirm", "efficientnet_b0_16_mean_std", "research/results/EXP-017-FUSION/fusion_confirm_once.json", confirm["rgb_only_confirm_refit"], videos=42, groups=21, adopted="prior_candidate"))
    zero = json.loads((results / "EXP-026-ZERO-SHOT" / "surveillance_fight.json").read_text(encoding="utf-8"))
    for name, payload in zero["models"].items():
        rows.append(row("FAZ26", "surveillance_fight_zeroshot", name, "research/results/EXP-026-ZERO-SHOT/surveillance_fight.json", payload, videos=300, groups=74, adopted="not_for_selection"))
    multi = json.loads((results / "EXP-032-MULTI" / "results.json").read_text(encoding="utf-8"))
    for key in (
        "airtlab_only",
        "vid_only",
        "combined_class_balanced_on_airtlab_folds",
        "dataset_balanced_on_airtlab_folds",
        "dataset_and_class_balanced_on_airtlab_folds",
        "train_vid_eval_airtlab_selection",
        "train_airtlab_eval_vid_development",
    ):
        layer = "vid_development_cv" if key == "vid_only" else "development_transfer" if key.startswith("train_") else "airtlab_selection"
        rows.append(row("EXP-032", layer, key, "research/results/EXP-032-MULTI/results.json", multi[key], adopted="false"))
    fusion = json.loads((results / "EXP-034-FUSION" / "rule_fusion.json").read_text(encoding="utf-8"))
    for method in fusion["methods"]:
        rows.append(row("EXP-034", "airtlab_selection_nested_oof", method["method"], "research/results/EXP-034-FUSION/rule_fusion.json", method, videos=168, groups=84, adopted="false"))
    augment = json.loads((results / "EXP-033-AUGMENT" / "results.json").read_text(encoding="utf-8"))
    for backbone, payload in augment["backbones"].items():
        for policy, metrics in payload["policies"].items():
            copied = {
                "balanced_accuracy": metrics.get("clean_ba"),
                "f1": metrics.get("clean_f1"),
                "brier": metrics.get("clean_brier"),
                "ece": metrics.get("clean_ece"),
                "evaluated": 168,
            }
            rows.append(row("EXP-033", f"selection_clean_after_{policy}", backbone, "research/results/EXP-033-AUGMENT/results.json", copied, videos=168, groups=84, adopted="false"))
    target = root / "research" / "phase_31_37" / "ALL_EXPERIMENTS_COMPARISON.csv"
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(len(rows))


if __name__ == "__main__":
    main()
