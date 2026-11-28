"""Doğrulama kümesinde duyarlılık. Test yok. Modeller yalnızca okunur."""

from __future__ import annotations

import csv
import json
import random
from pathlib import Path

import joblib
import numpy as np

from research.experiments.exp001_baseline.metrics import classification_metrics
from research.experiments.exp002_threshold.search import load_split
from research.experiments.exp003_classical.train import KEYS
from research.experiments.exp007_regularized.train import matrix


def text_metrics(labels, predicted) -> dict:
    return classification_metrics(
        ["VIOLENT" if item == 1 else "NON_VIOLENT" for item in labels],
        ["VIOLENT" if item == 1 else "NON_VIOLENT" for item in predicted],
    )


def rows_of(frame_dir: Path, sample_id: str) -> list[dict]:
    path = frame_dir / f"{sample_id}.csv"
    with path.open(encoding="utf-8", newline="") as handle:
        return [row for row in csv.DictReader(handle) if row.get("available_feature_components")]


def features_from_rows(rows: list[dict]) -> dict[str, float]:
    values = {key: [] for key in KEYS}
    pose = []
    people = []
    for row in rows:
        components = json.loads(row["available_feature_components"])
        for key in KEYS:
            values[key].append(float(components.get(key) or 0.0))
        if row.get("pose_quality"):
            pose.append(float(row["pose_quality"]))
        if row.get("person_count"):
            people.append(float(row["person_count"]))
    features = {}
    for key, series in values.items():
        features[f"{key}_max"] = max(series) if series else 0.0
        features[f"{key}_mean"] = sum(series) / len(series) if series else 0.0
    features["pose_quality_mean"] = sum(pose) / len(pose) if pose else 0.0
    features["person_count_mean"] = sum(people) / len(people) if people else 0.0
    features["frames"] = float(len(rows))
    return features


def matrix_from(samples: list[list[dict]], names: list[str]) -> np.ndarray:
    items = [features_from_rows(rows) for rows in samples]
    return np.array([[item[name] for name in names] for item in items], dtype=float)


def paired_ba(labels, groups, pred_a, pred_b, seed: int = 42, replicates: int = 1000) -> dict:
    by_group: dict[str, list[int]] = {}
    for index, group in enumerate(groups):
        by_group.setdefault(str(group), []).append(index)
    keys = sorted(by_group)
    rng = random.Random(seed)
    deltas = []
    for _ in range(replicates):
        drawn = [rng.choice(keys) for _key in keys]
        indexes = [item for key in drawn for item in by_group[key]]
        a = text_metrics(labels[indexes], pred_a[indexes])["balanced_accuracy"]
        b = text_metrics(labels[indexes], pred_b[indexes])["balanced_accuracy"]
        deltas.append((b or 0.0) - (a or 0.0))
    ordered = sorted(deltas)
    return {
        "mean_regularized_minus_frozen": float(np.mean(deltas)),
        "ci95_low": ordered[int(0.025 * (len(ordered) - 1))],
        "ci95_high": ordered[int(0.975 * (len(ordered) - 1))],
        "replicates": replicates,
        "seed": seed,
        "unit": "validation incident groups",
    }


def main() -> None:
    root = Path(__file__).resolve().parents[3]
    source = root / "research" / "results" / "EXP-001-FROZEN-BASELINE"
    frame_dir = source / "frame_metrics"
    out = root / "research" / "results" / "EXP-008-ABLATION"
    out.mkdir(parents=True, exist_ok=True)
    train_rows = load_split(source / "train_predictions.csv")
    val_rows = load_split(source / "validation_predictions.csv")
    names, train_x, train_y, train_groups = matrix(frame_dir, train_rows)
    _, val_x, val_y, val_groups = matrix(frame_dir, val_rows, names)
    frozen = joblib.load(root / "research" / "results" / "EXP-003-CLASSICAL" / "hist_gradient_boosting.joblib")
    regularized = joblib.load(root / "research" / "results" / "EXP-007-REGULARIZED-HGB" / "hist_gradient_boosting_regularized.joblib")
    frozen_pred = frozen.predict(val_x)
    regularized_pred = regularized.predict(val_x)
    cameras = {}
    for camera in sorted({row["camera_id"] for row in val_rows}):
        indexes = [index for index, row in enumerate(val_rows) if row["camera_id"] == camera]
        cameras[camera] = text_metrics(val_y[indexes], frozen_pred[indexes])
    cached = [rows_of(frame_dir, row["sample_id"]) for row in val_rows]
    conditions = {"clean": cached}
    conditions["drop_every_second_frame"] = [rows[::2] or rows[:1] for rows in cached]
    conditions["drop_two_of_three_frames"] = [rows[::3] or rows[:1] for rows in cached]
    for threshold in (0.5, 0.7, 0.85):
        conditions[f"pose_quality_at_least_{threshold}"] = [
            [row for row in rows if float(row.get("pose_quality") or 0.0) >= threshold] or rows[:1]
            for rows in cached
        ]
    rng = random.Random(42)
    missing = []
    for rows in cached:
        kept = [row for row in rows if rng.random() >= 0.5]
        missing.append(kept or rows[:1])
    conditions["random_half_frames_missing_seed42"] = missing
    scored = {}
    for name, samples in conditions.items():
        values = matrix_from(samples, names)
        predicted = frozen.predict(values)
        scored[name] = text_metrics(val_y, predicted)
    correlation = np.corrcoef(train_x, rowvar=False)
    pairs = []
    for i, left in enumerate(names):
        for j in range(i + 1, len(names)):
            value = float(correlation[i, j])
            if value == value and abs(value) >= 0.85:
                pairs.append({"left": left, "right": names[j], "pearson_r": value})
    payload = {
        "test_used": False,
        "validation_paired_bootstrap_regularized_minus_frozen": paired_ba(val_y, val_groups, frozen_pred, regularized_pred),
        "frozen_validation_by_camera": cameras,
        "frozen_validation_sensitivity": scored,
        "train_feature_correlation_abs_at_least_0_85": pairs,
        "train_videos": int(len(train_rows)),
        "validation_videos": int(len(val_rows)),
        "train_groups": int(len(set(train_groups))),
    }
    (out / "sensitivity.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print("sensitivity", scored["clean"]["balanced_accuracy"], scored["drop_every_second_frame"]["balanced_accuracy"])


if __name__ == "__main__":
    main()
