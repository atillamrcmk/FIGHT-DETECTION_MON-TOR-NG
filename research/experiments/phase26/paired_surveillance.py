"""Grup bootstrap ile harici BA farkları. Skor dosyasını değiştirmez. GPU kullanmaz."""

from __future__ import annotations

import json
import random
from pathlib import Path

import joblib
import numpy as np

from research.experiments.exp003_classical.train import video_features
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


def predictions(labels: np.ndarray, scores: np.ndarray) -> np.ndarray:
    return (np.asarray(scores) >= 0.5).astype(float)


def paired(labels: np.ndarray, groups: np.ndarray, left: np.ndarray, right: np.ndarray, seed: int = 23) -> dict:
    by_group: dict[str, list[int]] = {}
    for index, group in enumerate(groups):
        by_group.setdefault(str(group), []).append(index)
    keys = sorted(by_group)
    rng = random.Random(seed)
    values = []
    for _ in range(1000):
        drawn = [rng.choice(keys) for _key in keys]
        indexes = [item for key in drawn for item in by_group[key]]
        left_ba = metric_bundle(labels[indexes], left[indexes])["balanced_accuracy"]
        right_ba = metric_bundle(labels[indexes], right[indexes])["balanced_accuracy"]
        values.append((left_ba or 0.0) - (right_ba or 0.0))
    ordered = sorted(values)
    return {
        "mean": float(np.mean(values)),
        "ci95_low": ordered[int(0.025 * (len(ordered) - 1))],
        "ci95_high": ordered[int(0.975 * (len(ordered) - 1))],
        "excludes_zero": bool(ordered[int(0.025 * (len(ordered) - 1))] > 0 or ordered[int(0.975 * (len(ordered) - 1))] < 0),
        "replicates": 1000,
        "seed": seed,
        "groups": len(keys),
    }


def main() -> None:
    root = repo_root()
    out = root / "research" / "results" / "EXP-026-ZERO-SHOT"
    locked = json.loads((out / "surveillance_fight.json").read_text(encoding="utf-8"))
    rows = [json.loads(line) for line in (root / "research" / "datasets" / "manifests" / "surveillance_fight.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    labels = np.array([1 if row["normalized_label"] == "VIOLENT" else 0 for row in rows])
    groups = np.array([row["incident_group_id"] for row in rows])
    assignment = load_assignment(root)
    train_rows, _validation = development_rows(root)
    selection = subset(train_rows, set(assignment["selection_groups"]))
    selection_y = labels_of(selection)
    selection_groups = groups_of(selection)
    scores = {}
    for key, folder in {
        "efficientnet_b0_16_mean_std": "surveillance_efficientnet_b0_16",
        "mobilenet_v3_large_16_mean_std": "surveillance_mobilenet_v3_large_16",
        "resnet18_16_mean_std": "surveillance_resnet18_16",
    }.items():
        external = pack(np.stack([np.load(root / "research" / "datasets" / "embedding_cache" / folder / f"{row['sample_id']}.npz")["embedding"] for row in rows]), "mean_std")
        cache_name = "efficientnet_b0_16" if "efficientnet" in key else folder.removeprefix("surveillance_")
        train_x = pack(load_embeddings(root / "research" / "datasets" / "embedding_cache" / cache_name, selection, 16), "mean_std")
        scores[key] = logistic().fit(train_x, selection_y).predict_proba(external)[:, 1]
    r3d_external = np.stack([np.load(root / "research" / "datasets" / "embedding_cache" / "surveillance_r3d_18_16" / f"{row['sample_id']}.npz")["embedding"].reshape(-1) for row in rows])
    train_r3d = np.stack([np.load(root / "research" / "datasets" / "embedding_cache" / "r3d_18_16" / f"{row['sample_id']}.npz")["embedding"].reshape(-1) for row in selection])
    scores["r3d18"] = logistic().fit(train_r3d, selection_y).predict_proba(r3d_external)[:, 1]
    frame_dir = out / "frame_metrics"
    names, pose_x, _y, _g = matrix(root / "research" / "results" / "EXP-001-FROZEN-BASELINE" / "frame_metrics", selection)
    scores["pose_logistic"] = logistic().fit(pose_x, selection_y).predict_proba(np.array([[video_features(frame_dir, row["sample_id"])[name] for name in names] for row in rows], dtype=float))[:, 1]
    feature_names = [item["feature"] for item in json.loads((root / "research" / "results" / "EXP-003-CLASSICAL" / "feature_separation.json").read_text(encoding="utf-8"))]
    pose_matrix = np.array([[video_features(frame_dir, row["sample_id"])[name] for name in feature_names] for row in rows], dtype=float)
    hgb = joblib.load(root / "research" / "results" / "EXP-003-CLASSICAL" / "hist_gradient_boosting.joblib")
    scores["frozen_hgb"] = hgb.predict_proba(pose_matrix)[:, 1]
    pose_oof, _ba = group_oof(pose_x, selection_y, selection_groups)
    rgb_oof, _ba = group_oof(pack(load_embeddings(root / "research" / "datasets" / "embedding_cache" / "efficientnet_b0_16", selection, 16), "mean_std"), selection_y, selection_groups)
    r3d_oof, _ba = group_oof(train_r3d, selection_y, selection_groups)
    meta = logistic().fit(np.column_stack([pose_oof, rgb_oof, r3d_oof]), selection_y)
    scores["logistic_stack_pose_rgb_r3d"] = meta.predict_proba(np.column_stack([scores["pose_logistic"], scores["efficientnet_b0_16_mean_std"], scores["r3d18"]]))[:, 1]
    decisions = {
        json.loads(line)["sample_id"]: json.loads(line)
        for line in (out / "rule_decisions.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    }
    rule = np.array([1.0 if decisions[row["sample_id"]].get("prediction") == "VIOLENT" else 0.0 for row in rows])
    hard = {key: predictions(labels, value) for key, value in scores.items()}
    hard["live_alarm_rule"] = rule
    for key, pred in hard.items():
        reproduced = metric_bundle(labels, pred)["balanced_accuracy"]
        locked_ba = locked["models"][key]["balanced_accuracy"]
        if abs(reproduced - locked_ba) > 1e-9:
            raise RuntimeError(f"{key} yeniden üretilemedi: {reproduced} != {locked_ba}")
    pairs = {
        "resnet18_minus_efficientnet": paired(labels, groups, hard["resnet18_16_mean_std"], hard["efficientnet_b0_16_mean_std"]),
        "resnet18_minus_live_rule": paired(labels, groups, hard["resnet18_16_mean_std"], hard["live_alarm_rule"]),
        "stack_minus_resnet18": paired(labels, groups, hard["logistic_stack_pose_rgb_r3d"], hard["resnet18_16_mean_std"]),
        "stack_minus_efficientnet": paired(labels, groups, hard["logistic_stack_pose_rgb_r3d"], hard["efficientnet_b0_16_mean_std"]),
        "efficientnet_minus_live_rule": paired(labels, groups, hard["efficientnet_b0_16_mean_std"], hard["live_alarm_rule"]),
        "frozen_hgb_minus_live_rule": paired(labels, groups, hard["frozen_hgb"], hard["live_alarm_rule"]),
        "stack_minus_live_rule": paired(labels, groups, hard["logistic_stack_pose_rgb_r3d"], hard["live_alarm_rule"]),
    }
    payload = {
        "protocol": "Paired group bootstrap of balanced accuracy on the locked external scores. Threshold 0.5. This file does not select a model.",
        "seed": 23,
        "pairs": pairs,
        "single_model_bootstrap_source": "research/experiments/exp019_camera/run.py bootstrap, already stored in surveillance_fight.json",
    }
    # Touch the existing bootstrap helper so the seed path stays the one used for the locked file.
    _ = bootstrap
    target = out / "surveillance_fight_paired.json"
    target.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print("wrote", target)


if __name__ == "__main__":
    main()
