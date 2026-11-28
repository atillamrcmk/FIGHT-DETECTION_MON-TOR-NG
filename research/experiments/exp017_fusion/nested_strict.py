"""Dış katın eğitim gruplarında iç OOF ile meta-model. Aynı bölünmüş OOF yığını seçim sayılmaz."""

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


def main() -> None:
    root = repo_root()
    out = root / "research" / "results" / "EXP-017-FUSION" / "fusion_nested_strict.json"
    if out.exists():
        raise SystemExit(f"Sonuç korunuyor: {out}")
    assignment = load_assignment(root)
    train_rows, _validation = development_rows(root)
    selection = subset(train_rows, set(assignment["selection_groups"]))
    labels = labels_of(selection)
    groups = groups_of(selection)
    source = root / "research" / "results" / "EXP-001-FROZEN-BASELINE" / "frame_metrics"
    names, pose_x, _y, _g = matrix(source, selection)
    rgb_x = pack(
        load_embeddings(root / "research" / "datasets" / "embedding_cache" / "efficientnet_b0_16", selection, 16),
        "mean_std",
    )
    r3d_dir = root / "research" / "datasets" / "embedding_cache" / "r3d_18_16"
    r3d_x = np.stack([np.load(r3d_dir / f"{row['sample_id']}.npz")["embedding"].reshape(-1) for row in selection])
    quality = pose_x[:, names.index("pose_quality_mean")]
    pose_oof, pose_ba = group_oof(pose_x, labels, groups)
    rgb_oof, rgb_ba = group_oof(rgb_x, labels, groups)
    r3d_oof, r3d_ba = group_oof(r3d_x, labels, groups)
    methods = {
        "pose_only": np.zeros(len(labels)),
        "rgb_only": np.zeros(len(labels)),
        "r3d_only": np.zeros(len(labels)),
        "equal_average_pose_rgb": np.zeros(len(labels)),
        "weighted_average_inner": np.zeros(len(labels)),
        "logistic_stacking_pose_rgb": np.zeros(len(labels)),
        "logistic_stacking_pose_rgb_r3d": np.zeros(len(labels)),
        "calibrated_equal_average": np.zeros(len(labels)),
        "quality_aware_q25": np.zeros(len(labels)),
    }
    chosen_weights = []
    outer = list(GroupKFold(n_splits=5).split(rgb_x, labels, groups))
    for train, held in outer:
        inner_pose, _ba = group_oof(pose_x[train], labels[train], groups[train], splits=4)
        inner_rgb, _ba = group_oof(rgb_x[train], labels[train], groups[train], splits=4)
        inner_r3d, _ba = group_oof(r3d_x[train], labels[train], groups[train], splits=4)
        best_weight = 1.0
        best_value = -1.0
        for step in range(11):
            weight = step / 10.0
            mixed = weight * inner_rgb + (1.0 - weight) * inner_pose
            value = metric_bundle(labels[train], mixed)["balanced_accuracy"]
            if value > best_value:
                best_value = value
                best_weight = weight
        chosen_weights.append(best_weight)
        stack_pose_rgb = logistic().fit(np.column_stack([inner_pose, inner_rgb]), labels[train])
        stack_three = logistic().fit(np.column_stack([inner_pose, inner_rgb, inner_r3d]), labels[train])
        pose_cal = IsotonicRegression(out_of_bounds="clip").fit(inner_pose, labels[train])
        rgb_cal = IsotonicRegression(out_of_bounds="clip").fit(inner_rgb, labels[train])
        threshold = float(np.quantile(quality[train], 0.25))
        pose_model = logistic().fit(pose_x[train], labels[train])
        rgb_model = logistic().fit(rgb_x[train], labels[train])
        r3d_model = logistic().fit(r3d_x[train], labels[train])
        held_pose = pose_model.predict_proba(pose_x[held])[:, 1]
        held_rgb = rgb_model.predict_proba(rgb_x[held])[:, 1]
        held_r3d = r3d_model.predict_proba(r3d_x[held])[:, 1]
        held_design_two = np.column_stack([held_pose, held_rgb])
        held_design_three = np.column_stack([held_pose, held_rgb, held_r3d])
        methods["pose_only"][held] = held_pose
        methods["rgb_only"][held] = held_rgb
        methods["r3d_only"][held] = held_r3d
        methods["equal_average_pose_rgb"][held] = 0.5 * (held_pose + held_rgb)
        methods["weighted_average_inner"][held] = best_weight * held_rgb + (1.0 - best_weight) * held_pose
        methods["logistic_stacking_pose_rgb"][held] = stack_pose_rgb.predict_proba(held_design_two)[:, 1]
        methods["logistic_stacking_pose_rgb_r3d"][held] = stack_three.predict_proba(held_design_three)[:, 1]
        methods["calibrated_equal_average"][held] = 0.5 * (pose_cal.predict(held_pose) + rgb_cal.predict(held_rgb))
        methods["quality_aware_q25"][held] = np.where(
            quality[held] < threshold,
            held_pose,
            0.5 * (held_pose + held_rgb),
        )
    rows = []
    for name, scores in methods.items():
        fold_values = [metric_bundle(labels[held], scores[held])["balanced_accuracy"] for _train, held in outer]
        bundle = metric_bundle(labels, scores)
        rows.append(
            {
                "method": name,
                "selection_fold_mean_balanced_accuracy": float(np.mean(fold_values)),
                "selection_pooled_balanced_accuracy": bundle["balanced_accuracy"],
                "f1": bundle["f1"],
                "mcc": bundle["mcc"],
                "brier": bundle["brier"],
            }
        )
    singles = {item["method"]: item["selection_fold_mean_balanced_accuracy"] for item in rows if item["method"] in {"pose_only", "rgb_only", "r3d_only"}}
    best_single = max(singles, key=singles.get)
    fusion = [item for item in rows if item["method"] not in singles]
    best_fusion = max(fusion, key=lambda item: item["selection_fold_mean_balanced_accuracy"])
    payload = {
        "protocol": "Outer GroupKFold. Meta-model sees only inner out-of-fold scores from the outer training groups. Held groups are scored by base models fit on the outer training groups.",
        "reference_oof_fold_mean": {"pose": pose_ba, "rgb16_mean_std": rgb_ba, "r3d18": r3d_ba},
        "methods": rows,
        "best_single": best_single,
        "best_single_selection_ba": singles[best_single],
        "best_fusion": best_fusion,
        "adopted": best_fusion["selection_fold_mean_balanced_accuracy"] > singles[best_single],
        "inner_rgb_weights": chosen_weights,
        "same_split_stack_not_used": "fusion_nested.json logistic_stacking_pose_rgb_r3d used base OOF scores whose training folds had seen the held groups. It is not the adoption number.",
        "flow_included": False,
        "confirm_scored": False,
        "test_used": False,
    }
    out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(best_single, singles[best_single], best_fusion["method"], best_fusion["selection_fold_mean_balanced_accuracy"], payload["adopted"])


if __name__ == "__main__":
    main()
