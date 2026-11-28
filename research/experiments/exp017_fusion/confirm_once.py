"""Seçilen yığının onay bölümü. Onay, sıralamayı değiştirmez."""

from __future__ import annotations

import json

import numpy as np

from research.experiments.exp007_regularized.train import matrix
from research.experiments.exp010_temporal.train import load_embeddings
from research.experiments.exp013_efficientnet.pool import pack
from research.experiments.phase23.protocol import (
    development_rows,
    fit_score,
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
    out = root / "research" / "results" / "EXP-017-FUSION" / "fusion_confirm_once.json"
    if out.exists():
        raise SystemExit(f"Sonuç korunuyor: {out}")
    assignment = load_assignment(root)
    train_rows, _validation = development_rows(root)
    selection = subset(train_rows, set(assignment["selection_groups"]))
    confirm = subset(train_rows, set(assignment["confirm_groups"]))
    source = root / "research" / "results" / "EXP-001-FROZEN-BASELINE" / "frame_metrics"
    _names, pose_s, labels, _groups = matrix(source, selection)
    _names, pose_c, confirm_y, _g = matrix(source, confirm, _names)
    rgb_s = pack(load_embeddings(root / "research" / "datasets" / "embedding_cache" / "efficientnet_b0_16", selection, 16), "mean_std")
    rgb_c = pack(load_embeddings(root / "research" / "datasets" / "embedding_cache" / "efficientnet_b0_16", confirm, 16), "mean_std")
    r3d_dir = root / "research" / "datasets" / "embedding_cache" / "r3d_18_16"
    r3d_s = np.stack([np.load(r3d_dir / f"{row['sample_id']}.npz")["embedding"].reshape(-1) for row in selection])
    r3d_c = np.stack([np.load(r3d_dir / f"{row['sample_id']}.npz")["embedding"].reshape(-1) for row in confirm])
    pose_oof, _ba = group_oof(pose_s, labels, groups_of(selection))
    rgb_oof, _ba = group_oof(rgb_s, labels, groups_of(selection))
    r3d_oof, _ba = group_oof(r3d_s, labels, groups_of(selection))
    meta = logistic().fit(np.column_stack([pose_oof, rgb_oof, r3d_oof]), labels)
    pose_model = logistic().fit(pose_s, labels)
    rgb_model = logistic().fit(rgb_s, labels)
    r3d_model = logistic().fit(r3d_s, labels)
    held = np.column_stack(
        [
            pose_model.predict_proba(pose_c)[:, 1],
            rgb_model.predict_proba(rgb_c)[:, 1],
            r3d_model.predict_proba(r3d_c)[:, 1],
        ]
    )
    fused = meta.predict_proba(held)[:, 1]
    payload = {
        "selected_on": "strict nested GroupKFold fold-mean balanced accuracy",
        "method": "logistic_stacking_pose_rgb_r3d",
        "confirm_changes_selection": False,
        "confirm_once": metric_bundle(confirm_y, fused),
        "rgb_only_confirm_refit": fit_score(rgb_s, labels, rgb_c, confirm_y),
        "videos": len(confirm),
        "groups": len(set(groups_of(confirm))),
        "flow_included": False,
        "test_used": False,
    }
    out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(payload["confirm_once"]["balanced_accuracy"], payload["rgb_only_confirm_refit"]["balanced_accuracy"])


if __name__ == "__main__":
    main()
