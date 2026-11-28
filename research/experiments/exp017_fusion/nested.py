"""Meta-model yalnızca dış katın eğitim gruplarındaki OOF skorlarıyla eğitilir."""

from __future__ import annotations

import json

import numpy as np
from sklearn.isotonic import IsotonicRegression
from sklearn.model_selection import GroupKFold

from research.experiments.exp007_regularized.train import matrix
from research.experiments.exp010_temporal.train import load_embeddings
from research.experiments.exp013_efficientnet.pool import pack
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


def fold_mean(labels, scores, groups) -> float:
    values = []
    for _train, held in GroupKFold(n_splits=5).split(scores.reshape(-1, 1), labels, groups):
        values.append(metric_bundle(labels[held], scores[held])["balanced_accuracy"])
    return float(np.mean(values))


def main() -> None:
    root = repo_root()
    out = root / "research" / "results" / "EXP-017-FUSION" / "fusion_nested.json"
    if out.exists():
        raise SystemExit(f"Sonuç korunuyor: {out}")
    assignment = load_assignment(root)
    train_rows, _validation = development_rows(root)
    selection = subset(train_rows, set(assignment["selection_groups"]))
    labels = labels_of(selection)
    groups = groups_of(selection)
    source = root / "research" / "results" / "EXP-001-FROZEN-BASELINE" / "frame_metrics"
    names, pose_x, _y, _g = matrix(source, selection)
    pose_oof, pose_ba = group_oof(pose_x, labels, groups)
    rgb_x = pack(
        load_embeddings(root / "research" / "datasets" / "embedding_cache" / "efficientnet_b0_16", selection, 16),
        "mean_std",
    )
    rgb_oof, rgb_ba = group_oof(rgb_x, labels, groups)
    r3d_dir = root / "research" / "datasets" / "embedding_cache" / "r3d_18_16"
    r3d_x = np.stack([np.load(r3d_dir / f"{row['sample_id']}.npz")["embedding"].reshape(-1) for row in selection])
    r3d_oof, r3d_ba = group_oof(r3d_x, labels, groups)
    folds = list(GroupKFold(n_splits=5).split(rgb_x, labels, groups))
    quality = pose_x[:, names.index("pose_quality_mean")]

    def record(name: str, scores: np.ndarray) -> dict:
        return {
            "method": name,
            "selection_fold_mean_balanced_accuracy": fold_mean(labels, scores, groups),
            "selection_pooled_balanced_accuracy": metric_bundle(labels, scores)["balanced_accuracy"],
            "brier": metric_bundle(labels, scores)["brier"],
        }

    weight_scores = np.zeros(len(labels))
    chosen_weights = []
    for train, held in folds:
        best_weight = 0.0
        best_value = -1.0
        for step in range(11):
            weight = step / 10.0
            mixed = weight * rgb_oof[train] + (1.0 - weight) * pose_oof[train]
            value = metric_bundle(labels[train], mixed)["balanced_accuracy"]
            if value > best_value:
                best_value = value
                best_weight = weight
        chosen_weights.append(best_weight)
        weight_scores[held] = best_weight * rgb_oof[held] + (1.0 - best_weight) * pose_oof[held]

    def stack_scores(columns: list[np.ndarray]) -> np.ndarray:
        design = np.column_stack(columns)
        scores = np.zeros(len(labels))
        for train, held in folds:
            model = logistic()
            model.fit(design[train], labels[train])
            scores[held] = model.predict_proba(design[held])[:, 1]
        return scores

    calibrated = np.zeros(len(labels))
    for train, held in folds:
        pose_cal = IsotonicRegression(out_of_bounds="clip").fit(pose_oof[train], labels[train])
        rgb_cal = IsotonicRegression(out_of_bounds="clip").fit(rgb_oof[train], labels[train])
        calibrated[held] = 0.5 * (pose_cal.predict(pose_oof[held]) + rgb_cal.predict(rgb_oof[held]))

    quality_scores = np.zeros(len(labels))
    thresholds = []
    for train, held in folds:
        threshold = float(np.quantile(quality[train], 0.25))
        thresholds.append(threshold)
        use_pose = quality[held] < threshold
        quality_scores[held] = np.where(use_pose, pose_oof[held], 0.5 * (pose_oof[held] + rgb_oof[held]))

    methods = [
        record("pose_only", pose_oof),
        record("rgb_only", rgb_oof),
        record("r3d_only", r3d_oof),
        record("equal_average_pose_rgb", 0.5 * (pose_oof + rgb_oof)),
        record("weighted_average_inner", weight_scores),
        record("logistic_stacking_pose_rgb", stack_scores([pose_oof, rgb_oof])),
        record("logistic_stacking_pose_rgb_r3d", stack_scores([pose_oof, rgb_oof, r3d_oof])),
        record("calibrated_equal_average", calibrated),
        record("quality_aware_q25", quality_scores),
    ]
    singles = {"pose_only": pose_ba, "rgb_only": rgb_ba, "r3d_only": r3d_ba}
    best_single_name = max(singles, key=singles.get)
    fusion_names = {
        "equal_average_pose_rgb",
        "weighted_average_inner",
        "logistic_stacking_pose_rgb",
        "logistic_stacking_pose_rgb_r3d",
        "calibrated_equal_average",
        "quality_aware_q25",
    }
    best_fusion = max(
        (item for item in methods if item["method"] in fusion_names),
        key=lambda item: item["selection_fold_mean_balanced_accuracy"],
    )
    payload = {
        "protocol": "Base scores are group out-of-fold. Fusion parameters are fit on the outer training groups only.",
        "single_fold_mean_balanced_accuracy": singles,
        "best_single": best_single_name,
        "methods": methods,
        "best_fusion": best_fusion,
        "adopted": best_fusion["selection_fold_mean_balanced_accuracy"] > singles[best_single_name],
        "inner_rgb_weights": chosen_weights,
        "quality_thresholds": thresholds,
        "flow_included": False,
        "exploratory_0906_not_used": True,
        "confirm_scored": False,
        "test_used": False,
        "in_sample_stack_note": "EXP-017 fusion_results.json fit the stack on all selection OOF rows. This file replaces that comparison.",
    }
    out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(best_single_name, singles[best_single_name], best_fusion["method"], best_fusion["selection_fold_mean_balanced_accuracy"], payload["adopted"])


if __name__ == "__main__":
    main()
