"""Seçilen 16 kare mean_std başlığının kamera değerlendirmesi. Eski dosyanın üzerine yazmaz."""

from __future__ import annotations

import json

import numpy as np

from research.experiments.exp007_regularized.train import matrix
from research.experiments.exp010_temporal.train import load_embeddings
from research.experiments.exp013_efficientnet.pool import pack
from research.experiments.exp019_camera.run import bootstrap
from research.experiments.phase23.protocol import (
    development_rows,
    fit_score,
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
    out = root / "research" / "results" / "EXP-019-CAMERA" / "camera_selected_head.json"
    if out.exists():
        raise SystemExit(f"Sonuç korunuyor: {out}")
    assignment = load_assignment(root)
    train_rows, _validation = development_rows(root)
    selection = subset(train_rows, set(assignment["selection_groups"]))
    confirm = subset(train_rows, set(assignment["confirm_groups"]))
    source = root / "research" / "results" / "EXP-001-FROZEN-BASELINE" / "frame_metrics"
    names, selection_pose, selection_y, _groups = matrix(source, selection)
    _names, confirm_pose, confirm_y, confirm_groups = matrix(source, confirm, names)
    if "camera_id" in names:
        raise RuntimeError("Kamera kimliği özellikler arasında.")
    cache = root / "research" / "datasets" / "embedding_cache" / "efficientnet_b0_16"
    selection_rgb = pack(load_embeddings(cache, selection, 16), "mean_std")
    confirm_rgb = pack(load_embeddings(cache, confirm, 16), "mean_std")
    rgb_model = logistic().fit(selection_rgb, selection_y)
    pose_model = logistic().fit(selection_pose, selection_y)
    rgb_scores = rgb_model.predict_proba(confirm_rgb)[:, 1]
    pose_scores = pose_model.predict_proba(confirm_pose)[:, 1]
    by_camera = {}
    for camera in ("CAM-01", "CAM-02"):
        indexes = [index for index, row in enumerate(confirm) if row["camera_id"] == camera]
        by_camera[camera] = {
            "rgb16_mean_std": metric_bundle(confirm_y[indexes], rgb_scores[indexes]),
            "rgb_bootstrap": bootstrap(confirm_y[indexes], rgb_scores[indexes], confirm_groups[indexes]),
            "videos": len(indexes),
        }
    paired = []
    by_group: dict[str, dict[str, int]] = {}
    for index, row in enumerate(confirm):
        by_group.setdefault(row["incident_group_id"], {})[row["camera_id"]] = index
    for cameras in by_group.values():
        if "CAM-01" in cameras and "CAM-02" in cameras:
            left, right = cameras["CAM-01"], cameras["CAM-02"]
            paired.append(abs(float(rgb_scores[left] - rgb_scores[right])))
    transfer = {}
    for train_camera, eval_camera in (("CAM-01", "CAM-02"), ("CAM-02", "CAM-01")):
        train_rows_cam = [row for row in selection if row["camera_id"] == train_camera]
        eval_rows = [row for row in confirm if row["camera_id"] == eval_camera]
        train_index = [selection.index(row) for row in train_rows_cam]
        rgb_metrics = fit_score(
            pack(load_embeddings(cache, train_rows_cam, 16), "mean_std"),
            labels_of(train_rows_cam),
            pack(load_embeddings(cache, eval_rows, 16), "mean_std"),
            labels_of(eval_rows),
        )
        transfer[f"train_{train_camera}_eval_{eval_camera}"] = {
            "rgb16_mean_std": rgb_metrics,
            "pose": fit_score(
                selection_pose[train_index],
                labels_of(train_rows_cam),
                matrix(source, eval_rows, names)[1],
                labels_of(eval_rows),
            ),
            "train_videos": len(train_rows_cam),
            "eval_videos": len(eval_rows),
            "shared_groups": len(set(groups_of(train_rows_cam)) & set(groups_of(eval_rows))),
        }
    payload = {
        "model": "efficientnet_b0 16-frame mean_std",
        "note": "Confirm groups were already opened by EXP-013. This is the same confirm split, not a new holdout.",
        "confirm_by_camera": by_camera,
        "paired_same_incident": {
            "pairs": len(paired),
            "mean_rgb_abs_diff": float(np.mean(paired)) if paired else None,
        },
        "transfer": transfer,
        "pose_reference_kept": True,
        "camera_id_as_feature": False,
        "biometric_matching": False,
        "test_used": False,
    }
    out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print("pairs", len(paired), "cam1", by_camera["CAM-01"]["rgb16_mean_std"]["balanced_accuracy"])


if __name__ == "__main__":
    main()
