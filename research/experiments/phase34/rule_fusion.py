"""Kural skoru ile görüntü ve poz kollarının iç içe birleşimi. Harici küme yok."""

from __future__ import annotations

import csv
import json
import time

import numpy as np
from sklearn.model_selection import GroupKFold

from research.experiments.exp007_regularized.train import matrix
from research.experiments.exp010_temporal.train import load_embeddings
from research.experiments.exp013_efficientnet.pool import pack
from research.experiments.exp019_camera.run import bootstrap
from research.experiments.phase23.protocol import (
    development_rows,
    group_oof,
    groups_of,
    labels_of,
    load_assignment,
    logistic,
    metric_bundle,
    repo_root,
    subset,
)
from research.experiments.phase26.paired_surveillance import paired
from research.experiments.phase26.zeroshot_surveillance import ece


def scores_of(path, rows) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    by_id = {}
    with path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            by_id[row["sample_id"]] = row
    risk = []
    alarm = []
    quality = []
    for row in rows:
        source = by_id[row["sample_id"]]
        risk.append(float(source["max_risk_score"]) / 100.0)
        alarm.append(1.0 if source["prediction"] == "VIOLENT" else 0.0)
        quality.append(float(source["valid_observation_ratio"]))
    return np.array(risk), np.array(alarm), np.array(quality)


def summarize(name: str, labels, groups, scores, outer) -> dict:
    fold_values = [metric_bundle(labels[held], scores[held])["balanced_accuracy"] for _train, held in outer]
    bundle = metric_bundle(labels, scores)
    review = (scores >= 0.35) & (scores < 0.65)
    decided = ~review
    decided_ba = None
    if int(decided.sum()) > 0:
        decided_ba = metric_bundle(labels[decided], scores[decided])["balanced_accuracy"]
    return {
        "method": name,
        "selection_fold_mean_balanced_accuracy": float(np.mean(fold_values)),
        "selection_pooled_balanced_accuracy": bundle["balanced_accuracy"],
        "f1": bundle["f1"],
        "precision": bundle["precision"],
        "recall": bundle["recall"],
        "specificity": bundle["specificity"],
        "mcc": bundle["mcc"],
        "roc_auc": bundle["roc_auc"],
        "pr_auc": bundle["pr_auc"],
        "brier": bundle["brier"],
        "ece": ece(labels.astype(float), scores),
        "review_coverage": float(review.mean()),
        "decided_balanced_accuracy": decided_ba,
        "group_bootstrap": bootstrap(labels, scores, groups),
    }


def main() -> None:
    root = repo_root()
    out = root / "research" / "results" / "EXP-034-FUSION" / "rule_fusion.json"
    if out.exists():
        raise SystemExit(f"Sonuç korunuyor: {out}")
    assignment = load_assignment(root)
    train_rows, _validation = development_rows(root)
    selection = subset(train_rows, set(assignment["selection_groups"]))
    if any(row["split"] == "test" for row in selection):
        raise RuntimeError("Test videosu seçimde.")
    labels = labels_of(selection)
    groups = groups_of(selection)
    source = root / "research" / "results" / "EXP-001-FROZEN-BASELINE" / "frame_metrics"
    _names, pose_x, _y, _g = matrix(source, selection)
    rgb_x = pack(load_embeddings(root / "research" / "datasets" / "embedding_cache" / "efficientnet_b0_16", selection, 16), "mean_std")
    resnet_x = pack(load_embeddings(root / "research" / "datasets" / "embedding_cache" / "resnet18_16", selection, 16), "mean_std")
    r3d_x = np.stack(
        [
            np.load(root / "research" / "datasets" / "embedding_cache" / "r3d_18_16" / f"{row['sample_id']}.npz")["embedding"].reshape(-1)
            for row in selection
        ]
    )
    risk, alarm, observation = scores_of(root / "research" / "results" / "EXP-001-FROZEN-BASELINE" / "train_predictions.csv", selection)
    bases = {
        "rule_alarm": alarm,
        "rule_risk": risk,
        "pose": pose_x,
        "efficientnet": rgb_x,
        "resnet18": resnet_x,
        "r3d18": r3d_x,
    }
    fixed = {"rule_alarm", "rule_risk"}
    methods = {name: np.zeros(len(labels)) for name in (
        "rule_alarm",
        "rule_risk",
        "pose",
        "efficientnet",
        "resnet18",
        "r3d18",
        "equal_average_rule_pose_rgb_r3d",
        "stack_rule_efficientnet",
        "stack_pose_efficientnet_r3d",
        "stack_rule_pose_efficientnet_r3d",
        "observation_rule_or_efficientnet",
    )}
    started = time.perf_counter()
    outer = list(GroupKFold(n_splits=5).split(rgb_x, labels, groups))
    for train, held in outer:
        inner = {}
        held_scores = {}
        for name, values in bases.items():
            if name in fixed:
                inner[name] = values[train]
                held_scores[name] = values[held]
                continue
            inner[name], _ba = group_oof(values[train], labels[train], groups[train], splits=4)
            model = logistic().fit(values[train], labels[train])
            held_scores[name] = model.predict_proba(values[held])[:, 1]
        designs = {
            "stack_rule_efficientnet": ["rule_risk", "efficientnet"],
            "stack_pose_efficientnet_r3d": ["pose", "efficientnet", "r3d18"],
            "stack_rule_pose_efficientnet_r3d": ["rule_risk", "pose", "efficientnet", "r3d18"],
        }
        fitted = {}
        for name, columns in designs.items():
            fitted[name] = logistic().fit(np.column_stack([inner[column] for column in columns]), labels[train])
        for name in ("rule_alarm", "rule_risk", "pose", "efficientnet", "resnet18", "r3d18"):
            methods[name][held] = held_scores[name]
        methods["equal_average_rule_pose_rgb_r3d"][held] = np.mean(
            np.column_stack([held_scores[name] for name in ("rule_risk", "pose", "efficientnet", "r3d18")]),
            axis=1,
        )
        for name, columns in designs.items():
            methods[name][held] = fitted[name].predict_proba(np.column_stack([held_scores[column] for column in columns]))[:, 1]
        methods["observation_rule_or_efficientnet"][held] = np.where(
            observation[held] < 0.5,
            held_scores["rule_alarm"],
            held_scores["efficientnet"],
        )
    rows = [summarize(name, labels, groups, scores, outer) for name, scores in methods.items()]
    singles = {"rule_alarm", "rule_risk", "pose", "efficientnet", "resnet18", "r3d18"}
    best_single = max((row for row in rows if row["method"] in singles), key=lambda row: row["selection_fold_mean_balanced_accuracy"])
    best_fusion = max((row for row in rows if row["method"] not in singles), key=lambda row: row["selection_fold_mean_balanced_accuracy"])
    single_scores = methods[best_single["method"]]
    fusion_scores = methods[best_fusion["method"]]
    payload = {
        "protocol": "Outer GroupKFold on AIRTLab selection groups. Meta-models see inner out-of-fold scores only. The live 40/70 rule is not refit. Surveillance Fight and the sealed test are not read. Selective balanced accuracy does not choose the model.",
        "videos": len(selection),
        "groups": int(len(set(groups))),
        "fit_seconds": time.perf_counter() - started,
        "methods": rows,
        "best_single": best_single["method"],
        "best_single_ba": best_single["selection_fold_mean_balanced_accuracy"],
        "best_fusion": best_fusion["method"],
        "best_fusion_ba": best_fusion["selection_fold_mean_balanced_accuracy"],
        "adopted": best_fusion["selection_fold_mean_balanced_accuracy"] > best_single["selection_fold_mean_balanced_accuracy"],
        "paired_best_fusion_minus_best_single": paired(labels, groups, (fusion_scores >= 0.5).astype(float), (single_scores >= 0.5).astype(float)),
        "thresholds_changed": False,
        "external_test_used": False,
        "sealed_airtlab_test_used": False,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(payload["best_single"], payload["best_single_ba"], payload["best_fusion"], payload["best_fusion_ba"], payload["adopted"])


if __name__ == "__main__":
    main()
