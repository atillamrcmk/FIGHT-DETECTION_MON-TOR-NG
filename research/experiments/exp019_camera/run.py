"""EXP-019. Kamera genellemesi. Aynı olayın iki kamerası seçim ve onay arasında ayrılmaz."""

from __future__ import annotations

import json
import random
from pathlib import Path

import numpy as np

from research.experiments.exp007_regularized.train import matrix
from research.experiments.exp010_temporal.train import load_embeddings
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


def bootstrap(labels, scores, groups, seed: int = 23) -> dict:
    by_group: dict[str, list[int]] = {}
    for index, group in enumerate(groups):
        by_group.setdefault(str(group), []).append(index)
    keys = sorted(by_group)
    rng = random.Random(seed)
    values = []
    for _ in range(1000):
        drawn = [rng.choice(keys) for _key in keys]
        indexes = [item for key in drawn for item in by_group[key]]
        values.append(metric_bundle(labels[indexes], scores[indexes])["balanced_accuracy"] or 0.0)
    ordered = sorted(values)
    return {
        "mean": float(np.mean(values)),
        "ci95_low": ordered[int(0.025 * (len(ordered) - 1))],
        "ci95_high": ordered[int(0.975 * (len(ordered) - 1))],
        "groups": len(keys),
    }


def main() -> None:
    root = repo_root()
    out = root / "research" / "results" / "EXP-019-CAMERA"
    if (out / "camera_results.json").exists():
        raise SystemExit(f"Sonuç korunuyor: {out}")
    out.mkdir(parents=True, exist_ok=True)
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
    selection_rgb = load_embeddings(cache, selection, 8).mean(axis=1)
    confirm_rgb = load_embeddings(cache, confirm, 8).mean(axis=1)
    pose_model = logistic()
    pose_model.fit(selection_pose, selection_y)
    rgb_model = logistic()
    rgb_model.fit(selection_rgb, selection_y)
    pose_scores = pose_model.predict_proba(confirm_pose)[:, 1]
    rgb_scores = rgb_model.predict_proba(confirm_rgb)[:, 1]
    by_camera = {}
    for camera in ("CAM-01", "CAM-02"):
        indexes = [index for index, row in enumerate(confirm) if row["camera_id"] == camera]
        by_camera[camera] = {
            "pose": metric_bundle(confirm_y[indexes], pose_scores[indexes]),
            "rgb8_mean": metric_bundle(confirm_y[indexes], rgb_scores[indexes]),
            "pose_bootstrap": bootstrap(confirm_y[indexes], pose_scores[indexes], confirm_groups[indexes]),
            "rgb_bootstrap": bootstrap(confirm_y[indexes], rgb_scores[indexes], confirm_groups[indexes]),
            "videos": len(indexes),
        }
    paired = []
    confirm_by_group: dict[str, dict[str, int]] = {}
    for index, row in enumerate(confirm):
        confirm_by_group.setdefault(row["incident_group_id"], {})[row["camera_id"]] = index
    for group, cameras in confirm_by_group.items():
        if "CAM-01" in cameras and "CAM-02" in cameras:
            left = cameras["CAM-01"]
            right = cameras["CAM-02"]
            paired.append(
                {
                    "group": group,
                    "pose_abs_diff": abs(float(pose_scores[left] - pose_scores[right])),
                    "rgb_abs_diff": abs(float(rgb_scores[left] - rgb_scores[right])),
                    "same_pose_decision": bool((pose_scores[left] >= 0.5) == (pose_scores[right] >= 0.5)),
                    "same_rgb_decision": bool((rgb_scores[left] >= 0.5) == (rgb_scores[right] >= 0.5)),
                }
            )
    transfer = {}
    for train_camera, eval_camera in (("CAM-01", "CAM-02"), ("CAM-02", "CAM-01")):
        train_rows_cam = [row for row in selection if row["camera_id"] == train_camera]
        eval_rows = [row for row in confirm if row["camera_id"] == eval_camera]
        train_index = [selection.index(row) for row in train_rows_cam]
        transfer[f"train_{train_camera}_eval_{eval_camera}"] = {
            "pose": fit_score(selection_pose[train_index], labels_of(train_rows_cam), matrix(source, eval_rows, names)[1], labels_of(eval_rows)),
            "rgb8_mean": fit_score(
                load_embeddings(cache, train_rows_cam, 8).mean(axis=1),
                labels_of(train_rows_cam),
                load_embeddings(cache, eval_rows, 8).mean(axis=1),
                labels_of(eval_rows),
            ),
            "train_videos": len(train_rows_cam),
            "eval_videos": len(eval_rows),
            "shared_groups": len(set(groups_of(train_rows_cam)) & set(groups_of(eval_rows))),
        }
    payload = {
        "protocol": "Onay grupları seçim gruplarından ayrıdır. Eğitim bir kamerada, değerlendirme diğer kamerada ve görülmemiş olaylardadır.",
        "confirm_by_camera": by_camera,
        "paired_same_incident": {
            "pairs": len(paired),
            "mean_pose_abs_diff": float(np.mean([item["pose_abs_diff"] for item in paired])) if paired else None,
            "mean_rgb_abs_diff": float(np.mean([item["rgb_abs_diff"] for item in paired])) if paired else None,
            "pose_decision_agreement": float(np.mean([item["same_pose_decision"] for item in paired])) if paired else None,
            "rgb_decision_agreement": float(np.mean([item["same_rgb_decision"] for item in paired])) if paired else None,
        },
        "transfer": transfer,
        "test_used": False,
        "camera_id_as_feature": False,
    }
    (out / "camera_results.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print("camera pairs", len(paired), "pose agree", payload["paired_same_incident"]["pose_decision_agreement"])


if __name__ == "__main__":
    main()
