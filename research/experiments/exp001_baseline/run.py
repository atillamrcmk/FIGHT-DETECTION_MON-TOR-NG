from __future__ import annotations

import csv
import json
import os
from pathlib import Path

from research.experiments.config import load_config
from research.experiments.environment import collect_environment
from research.experiments.exp001_baseline.audit import audit_rows, load_rows, rows_for_split
from research.experiments.exp001_baseline.evaluate import camera_table, dump_json, video_decision
from research.experiments.exp001_baseline.figures import save_figures
from research.experiments.exp001_baseline.metrics import (
    binary_arrays,
    classification_metrics,
    group_bootstrap,
    majority_label,
    pr_auc,
    roc_auc,
)
from research.experiments.exp001_baseline.session import analyze_video
from research.experiments.guard import require_live_defaults
from research.experiments.hashing import sha256_file
from research.experiments.seeds import apply_seeds


PREDICTION_FIELDS = [
    "sample_id", "label", "prediction", "status", "observation_status", "max_risk_score", "mean_risk_score",
    "median_risk_score", "p95_risk_score", "normal_ms", "warning_ms", "alarm_ms", "alarm_count",
    "first_alarm_time_ms", "processed_frames", "valid_observation_ratio", "processing_time_ms", "mean_fps",
    "camera_id", "incident_group_id", "split", "secondary_warning", "components_at_max", "intervals",
    "relative_path",
]


def prepare(root: Path) -> tuple[dict, list[dict], Path]:
    config = load_config(root / "research" / "configs" / "exp001_frozen_baseline.json")
    require_live_defaults(config)
    result = root / "research" / "results" / config["experiment_id"]
    if result.exists():
        raise FileExistsError(f"Sonuç klasörü zaten var: {result}")
    result.mkdir(parents=True)
    rows = load_rows(
        root / "research" / "datasets" / "manifests" / "airtlab.jsonl",
        root / "research" / "datasets" / "splits" / "airtlab_seed42.json",
    )
    audit = audit_rows(rows)
    if audit["mixed_split_groups"] or audit["mixed_label_groups"] or audit["camera_pair_problems"] or audit["split_mismatches"]:
        dump_json(result / "dataset_audit.json", audit)
        raise RuntimeError("Veri ayrımı denetimi başarısız. Split değiştirilmedi.")
    protocol = (root / "research" / "phase_03" / "BASELINE_PROTOCOL.md").read_text(encoding="utf-8")
    (result / "protocol.md").write_text(protocol, encoding="utf-8")
    (result / "config.json").write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")
    environment = collect_environment(root)
    environment["packages"] = {
        "torch": environment.get("torch"),
        "requested_precision": config["precision"],
        "requested_device": config["device"],
    }
    environment["hashes"] = {
        "model": sha256_file(root / config["model_path"]),
        "manifest": sha256_file(root / "research" / "datasets" / "manifests" / "airtlab.jsonl"),
        "split": sha256_file(root / "research" / "datasets" / "splits" / "airtlab_seed42.json"),
        "protocol": sha256_file(root / "research" / "phase_03" / "BASELINE_PROTOCOL.md"),
        "config": sha256_file(root / "research" / "configs" / "exp001_frozen_baseline.json"),
    }
    environment["seed_report"] = apply_seeds(int(config["seed"]), bool(config["deterministic"]))
    weights = root / "project" / "models" / "fight_mobilenetv3_small.pth"
    environment["fight_classifier_weights_present"] = weights.is_file()
    dump_json(result / "environment.json", environment)
    dump_json(result / "dataset_audit.json", audit)
    return config, rows, result


def load_pose(root: Path, config: dict):
    import torch
    from ultralytics.utils import SETTINGS

    SETTINGS.update({"sync": False})
    if config["device"] == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("GPU FP32 istendi. CUDA yok. CPU'ya geçilmedi.")
    from app.config import AppConfig
    from app.detection.pose_detector import PoseDetector

    app = AppConfig()
    pose = PoseDetector(
        model_name=str(root / config["model_path"]),
        conf=app.detector.conf,
        iou=app.detector.iou,
        imgsz=app.detector.imgsz,
        device=config["device"],
    )
    return app, pose, False


def run_rows(app, pose, model_enabled: bool, rows: list[dict], root: Path, frame_dir: Path, log) -> list[dict]:
    frame_dir.mkdir(parents=True, exist_ok=True)
    summaries = []
    dataset_root = root / "research" / "datasets" / "raw" / "airtlab"
    for index, row in enumerate(rows, start=1):
        path = dataset_root / row["relative_path"]
        if not path.is_file():
            frames, status = [], "FAILED"
        else:
            frames, status = analyze_video(app, pose, path, model_enabled)
        _write_frames(frame_dir / f"{row['sample_id']}.csv", row["sample_id"], frames)
        decision = video_decision(frames, status)
        summary = {
            "sample_id": row["sample_id"],
            "label": row["label"],
            "camera_id": row.get("camera_id"),
            "incident_group_id": row["incident_group_id"],
            "split": row["split"],
            "relative_path": row["relative_path"],
            **decision,
        }
        summaries.append(summary)
        log(f"{index}/{len(rows)} {row['sample_id']} {summary['status']} {summary['prediction']}")
    return summaries


def _write_frames(path: Path, sample_id: str, frames: list[dict]) -> None:
    fields = [
        "sample_id", "frame_index", "timestamp_ms", "risk_score", "risk_level", "person_count",
        "pose_quality", "available_feature_components", "alarm_state", "processing_time_ms", "error_status",
    ]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in frames:
            writer.writerow(
                {
                    "sample_id": sample_id,
                    "frame_index": row.get("frame_index"),
                    "timestamp_ms": row.get("timestamp_ms"),
                    "risk_score": row.get("risk_score"),
                    "risk_level": row.get("risk_level"),
                    "person_count": row.get("person_count"),
                    "pose_quality": row.get("pose_quality"),
                    "available_feature_components": json.dumps(row.get("components") or {}, ensure_ascii=False),
                    "alarm_state": row.get("alarm_state"),
                    "processing_time_ms": row.get("processing_time_ms"),
                    "error_status": row.get("error_status"),
                }
            )


def write_predictions(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=PREDICTION_FIELDS, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            stored = dict(row)
            stored["components_at_max"] = json.dumps(row.get("components_at_max") or {}, ensure_ascii=False)
            stored["intervals"] = json.dumps(row.get("intervals") or [], ensure_ascii=False)
            writer.writerow(stored)


def metric_bundle(rows: list[dict], majority: str) -> dict:
    evaluated = [row for row in rows if row.get("status") == "COMPLETED" and row.get("prediction") in {"VIOLENT", "NON_VIOLENT"}]
    failed = [row for row in rows if row.get("status") != "COMPLETED"]
    labels = [row["label"] for row in evaluated]
    predictions = [row["prediction"] for row in evaluated]
    metrics = classification_metrics(labels, predictions)
    y, scores = binary_arrays(labels, [row["max_risk_score"] for row in evaluated])
    metrics["roc_auc"] = roc_auc(y, scores)
    metrics["pr_auc"] = pr_auc(y, scores)
    metrics["continuous_score"] = "max_risk_score"
    metrics["failed_excluded"] = len(failed)
    metrics["insufficient_observation"] = sum(1 for row in evaluated if row.get("observation_status") == "INSUFFICIENT")
    majority_predictions = [majority for _ in evaluated]
    metrics["majority_class_from_train"] = majority
    metrics["majority_baseline"] = classification_metrics(labels, majority_predictions)
    return metrics


def write_errors(folder: Path, rows: list[dict]) -> None:
    fields = [
        "split", "sample_id", "relative_path", "label", "prediction", "max_risk_score", "components_at_max",
        "camera_id", "valid_observation_ratio", "observation_status", "intervals", "incident_group_id",
    ]
    for name, predicate in (
        ("false_positives.csv", lambda row: row["label"] == "NON_VIOLENT" and row["prediction"] == "VIOLENT"),
        ("false_negatives.csv", lambda row: row["label"] == "VIOLENT" and row["prediction"] == "NON_VIOLENT"),
    ):
        with (folder / name).open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            for row in rows:
                if row.get("status") == "COMPLETED" and predicate(row):
                    stored = {key: row.get(key) for key in fields}
                    stored["components_at_max"] = json.dumps(row.get("components_at_max") or {}, ensure_ascii=False)
                    stored["intervals"] = json.dumps(row.get("intervals") or [], ensure_ascii=False)
                    writer.writerow(stored)


def write_camera_csv(path: Path, rows: list[dict]) -> None:
    fields = [
        "split", "incident_group_id", "label", "camera_a", "camera_b", "prediction_cam_a", "prediction_cam_b",
        "agreement", "outcome", "max_risk_abs_diff",
    ]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def smoke_subset(rows: list[dict]) -> list[dict]:
    chosen = []
    for label in ("VIOLENT", "NON_VIOLENT"):
        groups = []
        for row in rows:
            if row["split"] == "train" and row["label"] == label and row["incident_group_id"] not in groups:
                groups.append(row["incident_group_id"])
            if len(groups) == 1:
                break
        chosen.extend(row for row in rows if row["incident_group_id"] == groups[0])
    return chosen


def finish_split(name: str, rows: list[dict], majority: str, config: dict, result: Path, log) -> dict:
    metrics = metric_bundle(rows, majority)
    dump_json(result / f"{name}_metrics.json", metrics)
    cameras = camera_table(rows)
    for row in cameras:
        row["split"] = name
    bootstrap = group_bootstrap(rows, seed=int(config["seed"]), replicates=int(config["bootstrap_replicates"]))
    save_figures(name, rows, metrics, cameras, result / "figures", config["experiment_id"])
    log(f"{name} evaluated={metrics['evaluated']} f1={metrics['f1']}")
    return {"metrics": metrics, "bootstrap": bootstrap, "cameras": cameras}
