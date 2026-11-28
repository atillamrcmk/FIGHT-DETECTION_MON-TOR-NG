"""Test videosunu açmadan bölme, önbellek ve dondurulmuş modeli denetler."""

from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

import joblib
import numpy as np
from sklearn.inspection import permutation_importance
from sklearn.model_selection import GroupKFold

from research.experiments.exp002_threshold.search import load_split
from research.experiments.exp003_classical.train import video_features


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    root = Path(__file__).resolve().parents[2]
    manifest_path = root / "research" / "datasets" / "manifests" / "airtlab.jsonl"
    split_path = root / "research" / "datasets" / "splits" / "airtlab_seed42.json"
    rows = [json.loads(line) for line in manifest_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    assignment = json.loads(split_path.read_text(encoding="utf-8"))["groups"]
    by_split: dict[str, set[str]] = {"train": set(), "validation": set(), "test": set()}
    mismatches = []
    multi_label = []
    for row in rows:
        group = row["incident_group_id"]
        expected = assignment[group]
        if row["split"] != expected:
            mismatches.append(row["sample_id"])
        by_split[row["split"]].add(group)
        labels = {item["label"] for item in rows if item["incident_group_id"] == group}
        if len(labels) != 1:
            multi_label.append(group)
    overlaps = {
        "train_validation": sorted(by_split["train"] & by_split["validation"]),
        "train_test": sorted(by_split["train"] & by_split["test"]),
        "validation_test": sorted(by_split["validation"] & by_split["test"]),
    }
    cameras = {}
    for row in rows:
        cameras.setdefault(row["incident_group_id"], set()).add(row["camera_id"])
    incomplete_pairs = [group for group, cams in cameras.items() if cams != {"CAM-01", "CAM-02"}]
    cache = root / "research" / "datasets" / "pose_cache" / "yolov8n-pose-imgsz640-exp001"
    cached = {path.stem for path in cache.glob("*.npz")} if cache.exists() else set()
    test_ids = {row["sample_id"] for row in rows if row["split"] == "test"}
    train_ids = {row["sample_id"] for row in rows if row["split"] == "train"}
    val_ids = {row["sample_id"] for row in rows if row["split"] == "validation"}
    source = root / "research" / "results" / "EXP-001-FROZEN-BASELINE"
    frame_ids = {path.stem for path in (source / "frame_metrics").glob("*.csv")}
    train_rows = load_split(source / "train_predictions.csv")
    val_rows = load_split(source / "validation_predictions.csv")
    groups = np.array([row["incident_group_id"] for row in train_rows])
    fold_leaks = []
    splitter = GroupKFold(n_splits=5)
    dummy = np.zeros((len(train_rows), 1))
    labels = np.array([1 if row["label"] == "VIOLENT" else 0 for row in train_rows])
    for fold, (train_index, held_index) in enumerate(splitter.split(dummy, labels, groups), start=1):
        left = set(groups[train_index])
        right = set(groups[held_index])
        if left & right:
            fold_leaks.append(fold)
    model_path = root / "research" / "results" / "EXP-003-CLASSICAL" / "hist_gradient_boosting.joblib"
    model = joblib.load(model_path)
    names = list(video_features(source / "frame_metrics", train_rows[0]["sample_id"]))
    def matrix(items):
        return np.array(
            [[video_features(source / "frame_metrics", row["sample_id"])[name] for name in names] for row in items],
            dtype=float,
        )
    train_x = matrix(train_rows)
    val_x = matrix(val_rows)
    train_y = np.array([1 if row["label"] == "VIOLENT" else 0 for row in train_rows])
    val_y = np.array([1 if row["label"] == "VIOLENT" else 0 for row in val_rows])
    started = time.perf_counter()
    model.predict(val_x)
    predict_seconds = time.perf_counter() - started
    importance = {}
    for split_name, values, target in (("train", train_x, train_y), ("validation", val_x, val_y)):
        result = permutation_importance(
            model,
            values,
            target,
            n_repeats=30,
            random_state=42,
            scoring="balanced_accuracy",
            n_jobs=1,
        )
        importance[split_name] = [
            {
                "feature": name,
                "mean_balanced_accuracy_drop": float(result.importances_mean[index]),
                "std": float(result.importances_std[index]),
            }
            for index, name in enumerate(names)
        ]
    payload = {
        "group_counts": {key: len(value) for key, value in by_split.items()},
        "video_counts": {
            "train": len(train_ids),
            "validation": len(val_ids),
            "test": len(test_ids),
        },
        "overlaps": overlaps,
        "split_mismatches": mismatches,
        "multi_label_groups": sorted(set(multi_label)),
        "incomplete_camera_pairs": incomplete_pairs,
        "cache_count": len(cached),
        "cache_test_overlap": sorted(cached & test_ids),
        "frame_metrics_test_overlap": sorted(frame_ids & test_ids),
        "prediction_files_cover_only_train_val": set(row["sample_id"] for row in train_rows + val_rows) <= (train_ids | val_ids),
        "group_kfold_shared_groups": fold_leaks,
        "model_params": model.get_params(),
        "feature_names": names,
        "feature_count": len(names),
        "train_examples": len(train_rows),
        "validation_examples": len(val_rows),
        "model_sha256": sha256(model_path),
        "model_bytes": model_path.stat().st_size,
        "validation_predict_seconds": predict_seconds,
        "permutation_importance": importance,
        "uses_learned_scaler": hasattr(model, "named_steps"),
    }
    out = root / "research" / "phase_20" / "pretest_audit.json"
    out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps({key: payload[key] for key in payload if key != "permutation_importance"}, indent=2))


if __name__ == "__main__":
    main()
