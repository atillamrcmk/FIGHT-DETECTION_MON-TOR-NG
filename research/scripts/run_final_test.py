"""Dondurulmuş test kümesini açmaz. ALLOW_FINAL_TEST=1 olmadan çıkar.

Tek geçişte yalnızca üç sabit yöntem ölçülür: canlı alarm kuralı, dondurulmuş
hist gradient boosting ve eğitim kümesinden gelen çoğunluk sınıfı. Eşik ve
model değişmez. method_metrics.json varsa ikinci kez çalışmaz.
"""

from __future__ import annotations

import csv
import json
import os
import sys
import time
from pathlib import Path


def main() -> None:
    if os.environ.get("ALLOW_FINAL_TEST") != "1":
        raise SystemExit(
            "Test kümesi kilitli. Çalıştırmak için ALLOW_FINAL_TEST=1 gerekir. "
            "Model seçimi bu küme açılmadan dondurulmuştur."
        )
    root = Path(__file__).resolve().parents[2]
    sys.path[:0] = [str(root), str(root / "project")]
    import joblib
    import numpy as np

    from research.experiments.exp001_baseline.metrics import classification_metrics, majority_label, pr_auc, roc_auc
    from research.experiments.exp001_baseline.run import load_pose, run_rows
    from research.experiments.exp002_threshold.search import load_split
    from research.experiments.exp003_classical.train import video_features

    registry = json.loads((root / "research" / "models" / "registry.json").read_text(encoding="utf-8"))
    record = next(item for item in registry["models"] if item["model_id"] == "hist_gradient_boosting")
    if registry["selected_for_final_test"] != "hist_gradient_boosting":
        raise SystemExit("Kilitli aday hist_gradient_boosting değil. Test açılmadı.")
    out = root / "research" / "results" / "FINAL-TEST"
    if (out / "method_metrics.json").exists():
        raise SystemExit(f"Nihai test zaten tamamlanmış: {out}")
    out.mkdir(parents=True, exist_ok=True)
    manifest = root / "research" / "datasets" / "manifests" / "airtlab.jsonl"
    rows = [json.loads(line) for line in manifest.read_text(encoding="utf-8").splitlines() if line.strip()]
    test_rows = [row for row in rows if row["split"] == "test"]
    if len(test_rows) != 70 or len({row["incident_group_id"] for row in test_rows}) != 35:
        raise SystemExit("Test kümesi 70 video ve 35 grup değil. Test açılmadı.")
    train_rows = load_split(root / "research" / "results" / "EXP-001-FROZEN-BASELINE" / "train_predictions.csv")
    majority = majority_label([row["label"] for row in train_rows])
    config = json.loads((root / "research" / "configs" / "exp001_frozen_baseline.json").read_text(encoding="utf-8"))
    app, pose, model_enabled = load_pose(root, config)
    frame_dir = out / "frame_metrics"
    pending = [row for row in test_rows if not (frame_dir / f"{row['sample_id']}.csv").exists()]
    if pending:
        run_rows(app, pose, model_enabled, pending, root, frame_dir, print)
    summaries = []
    dataset_root = root / "research" / "datasets" / "raw" / "airtlab"
    for row in test_rows:
        path = frame_dir / f"{row['sample_id']}.csv"
        frames = _read_frames(path)
        from research.experiments.exp001_baseline.evaluate import video_decision

        decision = video_decision(frames, "COMPLETED" if frames else "FAILED")
        if not frames and not (dataset_root / row["relative_path"]).is_file():
            decision["status"] = "FAILED"
            decision["prediction"] = None
        summaries.append(
            {
                "sample_id": row["sample_id"],
                "label": row["label"],
                "camera_id": row.get("camera_id"),
                "incident_group_id": row["incident_group_id"],
                "split": row["split"],
                "relative_path": row["relative_path"],
                **decision,
            }
        )
    model = joblib.load(root / record["checkpoint"])
    names = record["feature_names"]
    started = time.perf_counter()
    matrix = []
    for row in summaries:
        features = video_features(frame_dir, row["sample_id"])
        matrix.append([features[name] for name in names])
    values = np.array(matrix, dtype=float)
    predicted = model.predict(values)
    probabilities = model.predict_proba(values)[:, 1]
    feature_predict_seconds = time.perf_counter() - started
    records = []
    for row, binary, score in zip(summaries, predicted, probabilities):
        completed = row.get("status") == "COMPLETED" and row.get("prediction") in {"VIOLENT", "NON_VIOLENT"}
        records.append(
            {
                "sample_id": row["sample_id"],
                "incident_group_id": row["incident_group_id"],
                "label": row["label"],
                "status": row.get("status"),
                "baseline_prediction": row.get("prediction") if completed else "",
                "hgb_prediction": ("VIOLENT" if int(binary) == 1 else "NON_VIOLENT") if completed else "",
                "hgb_score": float(score) if completed else "",
                "majority_prediction": majority if completed else "",
                "max_risk_score": row.get("max_risk_score") if completed else "",
                "mean_fps": row.get("mean_fps") if completed else "",
                "processing_time_ms": row.get("processing_time_ms"),
                "processed_frames": row.get("processed_frames"),
            }
        )
    _write_csv(out / "predictions.csv", records)
    completed = [item for item in records if item["status"] == "COMPLETED" and item["baseline_prediction"]]
    methods = {
        "baseline": _score(completed, "baseline_prediction", "max_risk_score"),
        "hist_gradient_boosting": _score(completed, "hgb_prediction", "hgb_score"),
        "majority_from_train": _score(completed, "majority_prediction", None),
    }
    fps_values = [float(item["mean_fps"]) for item in completed if item["mean_fps"] != ""]
    payload = {
        "lock": "ALLOW_FINAL_TEST was required. The source guard remains.",
        "model_id": "hist_gradient_boosting",
        "model_sha256": record["sha256"],
        "decision_threshold": 0.5,
        "majority_class_from_train": majority,
        "test_videos": len(test_rows),
        "test_groups": len({row["incident_group_id"] for row in test_rows}),
        "failed": len(test_rows) - len(completed),
        "failed_rate": (len(test_rows) - len(completed)) / len(test_rows),
        "pipeline_mean_fps": (sum(fps_values) / len(fps_values)) if fps_values else None,
        "hgb_feature_and_predict_seconds": feature_predict_seconds,
        "methods": methods,
    }
    (out / "method_metrics.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print("FINAL_TEST_DONE", payload["methods"]["hist_gradient_boosting"]["balanced_accuracy"])


def _score(rows: list[dict], prediction_key: str, score_key: str | None) -> dict:
    from research.experiments.exp001_baseline.metrics import classification_metrics, pr_auc, roc_auc

    labels = [row["label"] for row in rows]
    predictions = [row[prediction_key] for row in rows]
    metrics = classification_metrics(labels, predictions)
    if score_key is None:
        metrics["roc_auc"] = None
        metrics["pr_auc"] = None
        metrics["continuous_score"] = None
        return metrics
    scores = [float(row[score_key]) for row in rows]
    binary = [1 if label == "VIOLENT" else 0 for label in labels]
    metrics["roc_auc"] = roc_auc(binary, scores)
    metrics["pr_auc"] = pr_auc(binary, scores)
    metrics["continuous_score"] = score_key
    return metrics


def _read_frames(path: Path) -> list[dict]:
    if not path.exists():
        return []
    frames = []
    with path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            if not row.get("risk_score"):
                continue
            components = json.loads(row["available_feature_components"]) if row.get("available_feature_components") else {}
            frames.append(
                {
                    "risk_score": float(row["risk_score"]),
                    "risk_level": row["risk_level"],
                    "person_count": int(float(row["person_count"] or 0)),
                    "detected_person_count": int(float(row["person_count"] or 0)),
                    "pose_quality": float(row["pose_quality"]) if row.get("pose_quality") else None,
                    "components": components,
                    "alarm_state": row.get("alarm_state"),
                    "processing_time_ms": float(row["processing_time_ms"] or 0),
                    "timestamp_ms": float(row["timestamp_ms"] or 0),
                    "frame_duration_ms": None,
                    "error_status": row.get("error_status") or None,
                }
            )
    return frames


def _write_csv(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
