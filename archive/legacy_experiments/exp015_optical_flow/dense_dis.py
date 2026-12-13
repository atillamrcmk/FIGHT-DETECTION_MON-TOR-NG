"""DIS optik akış. Yalnızca seçim videoları. Farneback dosyasına yazmaz."""

from __future__ import annotations

import json
import time

import cv2
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.model_selection import GroupKFold

from research.experiments.exp007_regularized.train import matrix
from research.experiments.exp015_optical_flow.run import NAMES
from research.experiments.phase23.protocol import (
    development_rows,
    group_oof,
    groups_of,
    labels_of,
    load_assignment,
    metric_bundle,
    repo_root,
    subset,
)


def features_of(path) -> dict[str, float]:
    capture = cv2.VideoCapture(str(path))
    grays = []
    while True:
        ok, frame = capture.read()
        if not ok:
            break
        small = cv2.resize(frame, (160, 90), interpolation=cv2.INTER_AREA)
        grays.append(cv2.cvtColor(small, cv2.COLOR_BGR2GRAY))
    capture.release()
    if len(grays) < 2:
        return {name: 0.0 for name in NAMES}
    indexes = [int(round(i * (len(grays) - 1) / 15)) for i in range(16)]
    flow_model = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST)
    magnitudes = []
    entropies = []
    consistencies = []
    coherences = []
    for left, right in zip(indexes, indexes[1:]):
        flow = flow_model.calc(grays[left], grays[right], None)
        magnitude = np.sqrt(flow[:, :, 0] ** 2 + flow[:, :, 1] ** 2)
        magnitudes.append(magnitude)
        angle = np.arctan2(flow[:, :, 1], flow[:, :, 0])
        hist, _edges = np.histogram(angle, bins=8, range=(-np.pi, np.pi))
        prob = hist / max(int(hist.sum()), 1)
        entropies.append(float(-(prob[prob > 0] * np.log(prob[prob > 0])).sum()))
        vector = flow.reshape(-1, 2)
        mean_vector = vector.mean(axis=0)
        norm = np.linalg.norm(vector, axis=1) + 1e-6
        consistencies.append(float(np.mean(vector @ mean_vector / (norm * (np.linalg.norm(mean_vector) + 1e-6)))))
        coherences.append(float(magnitude.std() / (magnitude.mean() + 1e-6)))
    stack = np.stack(magnitudes)
    return {
        "flow_mean": float(stack.mean()),
        "flow_median": float(np.median(stack)),
        "flow_p95": float(np.percentile(stack, 95)),
        "flow_temporal_std": float(stack.mean(axis=(1, 2)).std()),
        "flow_direction_entropy": float(np.mean(entropies)),
        "flow_consistency": float(np.mean(consistencies)),
        "flow_camera_coherence": float(np.mean(coherences)),
    }


def hgb_oof(values, labels, groups) -> float:
    folds = []
    for train_index, held_index in GroupKFold(n_splits=5).split(values, labels, groups):
        model = HistGradientBoostingClassifier(
            max_iter=80,
            learning_rate=0.08,
            max_leaf_nodes=15,
            min_samples_leaf=20,
            l2_regularization=1.0,
            early_stopping=False,
            class_weight="balanced",
            random_state=42,
        )
        model.fit(values[train_index], labels[train_index])
        held = model.predict_proba(values[held_index])[:, 1]
        folds.append(metric_bundle(labels[held_index], held)["balanced_accuracy"])
    return float(np.mean(folds))


def main() -> None:
    root = repo_root()
    out = root / "research" / "results" / "EXP-015-OPTICAL-FLOW"
    target = out / "dis_results.json"
    if target.exists():
        raise SystemExit(f"Sonuç korunuyor: {target}")
    assignment = load_assignment(root)
    train_rows, _validation = development_rows(root)
    selection = subset(train_rows, set(assignment["selection_groups"]))
    manifest = {
        json.loads(line)["sample_id"]: json.loads(line)
        for line in (root / "research" / "datasets" / "manifests" / "airtlab.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    }
    cache = out / "dis_features.json"
    stored = json.loads(cache.read_text(encoding="utf-8")) if cache.exists() else {}
    started = time.perf_counter()
    for row in selection:
        if row["sample_id"] in stored:
            continue
        meta = manifest[row["sample_id"]]
        if meta["split"] == "test":
            raise RuntimeError("Test videosu okunamaz.")
        stored[row["sample_id"]] = features_of(root / "research" / "datasets" / "raw" / "airtlab" / meta["relative_path"])
        if len(stored) % 20 == 0:
            cache.write_text(json.dumps(stored), encoding="utf-8")
            print("dis", len(stored), flush=True)
    cache.write_text(json.dumps(stored), encoding="utf-8")
    values = np.array([[stored[row["sample_id"]][name] for name in NAMES] for row in selection], dtype=float)
    labels = labels_of(selection)
    groups = groups_of(selection)
    flow_ba = hgb_oof(values, labels, groups)
    source = root / "research" / "results" / "EXP-001-FROZEN-BASELINE" / "frame_metrics"
    _names, pose_x, _y, _g = matrix(source, selection)
    _scores, pose_ba = group_oof(pose_x, labels, groups)
    _both, both_ba = group_oof(np.concatenate([pose_x, values], axis=1), labels, groups)
    payload = {
        "method": "DIS PRESET_FAST on 16 temporal samples at 160x90",
        "videos": len(selection),
        "selection_flow_only_balanced_accuracy": flow_ba,
        "selection_pose_only_balanced_accuracy": pose_ba,
        "selection_pose_plus_flow_balanced_accuracy": both_ba,
        "adopted_into_hybrid": both_ba > pose_ba,
        "seconds": time.perf_counter() - started,
        "confirm_scored": False,
        "test_used": False,
        "identity_features": False,
    }
    target.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print("dis", flow_ba, "pose", pose_ba, "both", both_ba, payload["adopted_into_hybrid"])


if __name__ == "__main__":
    main()
