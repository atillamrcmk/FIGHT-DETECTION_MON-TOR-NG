"""Kural eklenmesinin üç kollu yığına farkı. Seçim dosyasını değiştirmez."""

from __future__ import annotations

import json

import numpy as np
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
    repo_root,
    subset,
)
from research.experiments.phase26.paired_surveillance import paired
from research.experiments.phase34.rule_fusion import scores_of


def main() -> None:
    root = repo_root()
    target = root / "research" / "results" / "EXP-034-FUSION" / "rule_gain_paired.json"
    if target.exists():
        raise SystemExit(f"Sonuç korunuyor: {target}")
    assignment = load_assignment(root)
    train_rows, _validation = development_rows(root)
    selection = subset(train_rows, set(assignment["selection_groups"]))
    labels = labels_of(selection)
    groups = groups_of(selection)
    _names, pose_x, _y, _g = matrix(root / "research" / "results" / "EXP-001-FROZEN-BASELINE" / "frame_metrics", selection)
    rgb_x = pack(load_embeddings(root / "research" / "datasets" / "embedding_cache" / "efficientnet_b0_16", selection, 16), "mean_std")
    r3d_x = np.stack([
        np.load(root / "research" / "datasets" / "embedding_cache" / "r3d_18_16" / f"{row['sample_id']}.npz")["embedding"].reshape(-1)
        for row in selection
    ])
    risk, _alarm, _observation = scores_of(root / "research" / "results" / "EXP-001-FROZEN-BASELINE" / "train_predictions.csv", selection)
    three = np.zeros(len(labels))
    four = np.zeros(len(labels))
    for train, held in GroupKFold(n_splits=5).split(rgb_x, labels, groups):
        pose, _ba = group_oof(pose_x[train], labels[train], groups[train], splits=4)
        rgb, _ba = group_oof(rgb_x[train], labels[train], groups[train], splits=4)
        r3d, _ba = group_oof(r3d_x[train], labels[train], groups[train], splits=4)
        pose_model = logistic().fit(pose_x[train], labels[train])
        rgb_model = logistic().fit(rgb_x[train], labels[train])
        r3d_model = logistic().fit(r3d_x[train], labels[train])
        held_pose = pose_model.predict_proba(pose_x[held])[:, 1]
        held_rgb = rgb_model.predict_proba(rgb_x[held])[:, 1]
        held_r3d = r3d_model.predict_proba(r3d_x[held])[:, 1]
        stack_three = logistic().fit(np.column_stack([pose, rgb, r3d]), labels[train])
        stack_four = logistic().fit(np.column_stack([risk[train], pose, rgb, r3d]), labels[train])
        three[held] = stack_three.predict_proba(np.column_stack([held_pose, held_rgb, held_r3d]))[:, 1]
        four[held] = stack_four.predict_proba(np.column_stack([risk[held], held_pose, held_rgb, held_r3d]))[:, 1]
    payload = {
        "comparison": "stack_rule_pose_efficientnet_r3d minus stack_pose_efficientnet_r3d",
        "paired_balanced_accuracy": paired(labels, groups, (four >= 0.5).astype(float), (three >= 0.5).astype(float)),
        "selection_used_only": True,
        "external_test_used": False,
    }
    target.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(payload["paired_balanced_accuracy"])


if __name__ == "__main__":
    main()
