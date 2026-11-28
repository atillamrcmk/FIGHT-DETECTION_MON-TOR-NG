"""EXP-017. Seçim OOF. Akış eklenmez. Eski 0.906 hedef değildir."""

from __future__ import annotations

import json

import numpy as np
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression

from research.experiments.exp007_regularized.train import matrix
from research.experiments.exp010_temporal.train import load_embeddings
from research.experiments.exp013_efficientnet.pool import pack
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


def quality_scores(pose, rgb, quality, threshold):
    return np.where(quality < threshold, pose, 0.5 * (pose + rgb))


def main() -> None:
    root = repo_root()
    out = root / "research" / "results" / "EXP-017-FUSION"
    if (out / "fusion_results.json").exists():
        raise SystemExit(f"Sonuç korunuyor: {out}")
    out.mkdir(parents=True, exist_ok=True)
    assignment = load_assignment(root)
    train_rows, _validation = development_rows(root)
    selection = subset(train_rows, set(assignment["selection_groups"]))
    labels = labels_of(selection)
    groups = groups_of(selection)
    source = root / "research" / "results" / "EXP-001-FROZEN-BASELINE" / "frame_metrics"
    names, pose_x, _y, _g = matrix(source, selection)
    pose_oof, pose_ba = group_oof(pose_x, labels, groups)
    rgb_x = pack(load_embeddings(root / "research" / "datasets" / "embedding_cache" / "efficientnet_b0_16", selection, 16), "mean_std")
    rgb_oof, rgb_ba = group_oof(rgb_x, labels, groups)
    members = {"pose": (pose_oof, pose_ba), "rgb16_mean_std": (rgb_oof, rgb_ba)}
    r3d_dir = root / "research" / "datasets" / "embedding_cache" / "r3d_18_16"
    if (r3d_dir / f"{selection[0]['sample_id']}.npz").exists() and all((r3d_dir / f"{row['sample_id']}.npz").exists() for row in selection):
        r3d_x = np.stack([np.load(r3d_dir / f"{row['sample_id']}.npz")["embedding"].reshape(-1) for row in selection])
        r3d_oof, r3d_ba = group_oof(r3d_x, labels, groups)
        members["r3d18"] = (r3d_oof, r3d_ba)
    best_name = max(members, key=lambda name: members[name][1])
    best_oof, best_ba = members[best_name]
    rgb_name = "rgb16_mean_std"
    pose_s, rgb_s = pose_oof, rgb_oof
    methods = []
    for weight in (0.0, 0.5, 1.0):
        scores = weight * rgb_s + (1.0 - weight) * pose_s
        methods.append({"method": {0.0: "pose_only", 0.5: "equal_average", 1.0: "rgb_only"}[weight], "selection_oof_balanced_accuracy": metric_bundle(labels, scores)["balanced_accuracy"]})
    stack = LogisticRegression(max_iter=2000, class_weight="balanced", random_state=42)
    design = np.column_stack([pose_s, rgb_s])
    stack.fit(design, labels)
    methods.append({"method": "logistic_stacking", "selection_oof_balanced_accuracy": metric_bundle(labels, stack.predict_proba(design)[:, 1])["balanced_accuracy"]})
    pose_cal = IsotonicRegression(out_of_bounds="clip").fit(pose_s, labels)
    rgb_cal = IsotonicRegression(out_of_bounds="clip").fit(rgb_s, labels)
    methods.append(
        {
            "method": "calibrated_equal_average",
            "selection_oof_balanced_accuracy": metric_bundle(labels, 0.5 * (pose_cal.predict(pose_s) + rgb_cal.predict(rgb_s)))["balanced_accuracy"],
        }
    )
    quality = pose_x[:, names.index("pose_quality_mean")]
    threshold = float(np.quantile(quality, 0.25))
    methods.append(
        {
            "method": "quality_aware_q25",
            "threshold": threshold,
            "selection_oof_balanced_accuracy": metric_bundle(labels, quality_scores(pose_s, rgb_s, quality, threshold))["balanced_accuracy"],
        }
    )
    best_fusion = max((item for item in methods if item["method"] not in {"pose_only", "rgb_only"}), key=lambda item: item["selection_oof_balanced_accuracy"])
    adopted = best_fusion["selection_oof_balanced_accuracy"] > best_ba
    payload = {
        "single_models": {name: value[1] for name, value in members.items()},
        "best_single": best_name,
        "best_single_selection_ba": best_ba,
        "methods": methods,
        "best_fusion": best_fusion,
        "adopted": adopted,
        "flow_included": False,
        "reason_flow_excluded": "EXP-015 pose-plus-flow selection BA was below pose alone.",
        "exploratory_0906_not_used": True,
        "test_used": False,
        "confirm_not_scored": "Fusion did not beat the best single on selection OOF." if not adopted else "scored separately",
    }
    (out / "fusion_results.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(best_name, best_ba, best_fusion["method"], best_fusion["selection_oof_balanced_accuracy"], "adopted", adopted)


if __name__ == "__main__":
    main()
