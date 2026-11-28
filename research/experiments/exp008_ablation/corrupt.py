"""Önceden seçilmiş doğrulama videolarında bellek içi bozulma. Orijinal dosya yazılmaz. Test yok."""

from __future__ import annotations

import json
import time
from pathlib import Path

import cv2
import joblib
import numpy as np

from research.experiments.exp001_baseline.metrics import classification_metrics
from research.experiments.exp001_baseline.run import load_pose
from research.experiments.exp001_baseline.session import score_frame
from research.experiments.exp002_threshold.search import load_split
from research.experiments.exp007_regularized.train import matrix
from research.experiments.exp008_ablation.sensitivity import features_from_rows


def choose(rows: list[dict]) -> list[dict]:
    chosen = []
    for label in ("VIOLENT", "NON_VIOLENT"):
        seen = []
        for row in sorted(rows, key=lambda item: (item["incident_group_id"], item["sample_id"])):
            if row["label"] != label or row["incident_group_id"] in seen:
                continue
            seen.append(row["incident_group_id"])
            chosen.append(row)
            if len(seen) == 4:
                break
    return chosen


def corrupt(frame: np.ndarray, kind: str, rng: np.random.Generator) -> np.ndarray:
    if kind == "clean":
        return frame
    if kind == "resolution":
        small = cv2.resize(frame, (320, 180), interpolation=cv2.INTER_AREA)
        return cv2.resize(small, (frame.shape[1], frame.shape[0]), interpolation=cv2.INTER_LINEAR)
    if kind == "gaussian_noise":
        noise = rng.normal(0, 15, frame.shape)
        return np.clip(frame.astype(np.float32) + noise, 0, 255).astype(np.uint8)
    if kind == "motion_blur":
        kernel = np.zeros((15, 15), dtype=np.float32)
        kernel[7, :] = 1.0 / 15.0
        return cv2.filter2D(frame, -1, kernel)
    if kind == "low_brightness":
        return np.clip(frame.astype(np.float32) * 0.4, 0, 255).astype(np.uint8)
    if kind == "jpeg":
        ok, encoded = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 20])
        if not ok:
            return frame
        return cv2.imdecode(encoded, cv2.IMREAD_COLOR)
    raise ValueError(kind)


def analyze(app, pose, path: Path, kind: str) -> list[dict]:
    capture = cv2.VideoCapture(str(path))
    fps = float(capture.get(cv2.CAP_PROP_FPS) or 0.0) or 30.0
    from research.experiments.exp001_baseline.session import FrameState

    state = FrameState(app)
    rows = []
    index = 0
    rng = np.random.default_rng(42)
    while True:
        ok, frame = capture.read()
        if not ok or frame is None:
            break
        if kind == "frame_drop" and index % 3 != 0:
            index += 1
            continue
        image = frame if kind == "frame_drop" else corrupt(frame, kind, rng)
        scored = score_frame(app, state, image, pose, False, fps)
        scored["available_feature_components"] = json.dumps(scored["components"])
        rows.append(scored)
        index += 1
    capture.release()
    return rows


def main() -> None:
    root = Path(__file__).resolve().parents[3]
    source = root / "research" / "results" / "EXP-001-FROZEN-BASELINE"
    out = root / "research" / "results" / "EXP-008-ABLATION"
    if (out / "corruption.json").exists():
        raise SystemExit("Bozulma sonucu zaten var.")
    config = json.loads((root / "research" / "configs" / "exp001_frozen_baseline.json").read_text(encoding="utf-8"))
    app, pose, _enabled = load_pose(root, config)
    val_rows = load_split(source / "validation_predictions.csv")
    manifest = {
        json.loads(line)["sample_id"]: json.loads(line)
        for line in (root / "research" / "datasets" / "manifests" / "airtlab.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    }
    selected = choose(val_rows)
    names, _train_x, _train_y, _groups = matrix(source / "frame_metrics", load_split(source / "train_predictions.csv"))
    model = joblib.load(root / "research" / "results" / "EXP-003-CLASSICAL" / "hist_gradient_boosting.joblib")
    labels = np.array([1 if row["label"] == "VIOLENT" else 0 for row in selected])
    kinds = ["clean", "resolution", "gaussian_noise", "motion_blur", "low_brightness", "jpeg", "frame_drop"]
    report = {"predeclared_sample_ids": [row["sample_id"] for row in selected], "groups": [row["incident_group_id"] for row in selected], "conditions": {}}
    started = time.perf_counter()
    for kind in kinds:
        features = []
        for row in selected:
            path = root / "research" / "datasets" / "raw" / "airtlab" / manifest[row["sample_id"]]["relative_path"]
            scored = analyze(app, pose, path, kind)
            item = features_from_rows(scored)
            features.append([item[name] for name in names])
            print(kind, row["sample_id"], len(scored), flush=True)
        predicted = model.predict(np.array(features, dtype=float))
        metrics = classification_metrics(
            ["VIOLENT" if item == 1 else "NON_VIOLENT" for item in labels],
            ["VIOLENT" if item == 1 else "NON_VIOLENT" for item in predicted],
        )
        report["conditions"][kind] = metrics
    report["seconds"] = time.perf_counter() - started
    report["test_used"] = False
    report["original_files_modified"] = False
    report["subset_size"] = len(selected)
    (out / "corruption.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("corruption done", report["conditions"]["clean"]["balanced_accuracy"])


if __name__ == "__main__":
    main()
