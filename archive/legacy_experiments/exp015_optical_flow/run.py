"""EXP-015. Farneback sahne akışı. Kişi kimliği yok. Seçim onayı görmez."""

from __future__ import annotations

import json
from pathlib import Path

import cv2
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.model_selection import GroupKFold

from research.experiments.exp007_regularized.train import matrix
from research.experiments.phase23.protocol import (
    development_rows,
    fit_score,
    group_oof,
    groups_of,
    labels_of,
    load_assignment,
    metric_bundle,
    repo_root,
    subset,
)

NAMES = [
    "flow_mean",
    "flow_median",
    "flow_p95",
    "flow_temporal_std",
    "flow_direction_entropy",
    "flow_consistency",
    "flow_camera_coherence",
]


def features_of(path: Path) -> dict[str, float]:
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
    magnitudes = []
    entropies = []
    consistencies = []
    coherences = []
    for left, right in zip(indexes, indexes[1:]):
        flow = cv2.calcOpticalFlowFarneback(grays[left], grays[right], None, 0.5, 2, 15, 2, 5, 1.2, 0)
        magnitude = np.sqrt(flow[:, :, 0] ** 2 + flow[:, :, 1] ** 2)
        magnitudes.append(magnitude)
        angle = np.arctan2(flow[:, :, 1], flow[:, :, 0])
        hist, _edges = np.histogram(angle, bins=8, range=(-np.pi, np.pi))
        prob = hist / max(hist.sum(), 1)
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


def hgb_oof(values, labels, groups) -> tuple[np.ndarray, float]:
    scores = np.zeros(len(labels))
    folds = []
    for train_index, held_index in GroupKFold(n_splits=5).split(values, labels, groups):
        model = HistGradientBoostingClassifier(
            max_iter=80, learning_rate=0.08, max_leaf_nodes=15, min_samples_leaf=20, l2_regularization=1.0, early_stopping=False, class_weight="balanced", random_state=42
        )
        model.fit(values[train_index], labels[train_index])
        held = model.predict_proba(values[held_index])[:, 1]
        scores[held_index] = held
        folds.append(metric_bundle(labels[held_index], held)["balanced_accuracy"])
    return scores, float(np.mean(folds))


def main() -> None:
    root = repo_root()
    out = root / "research" / "results" / "EXP-015-OPTICAL-FLOW"
    if (out / "flow_results.json").exists():
        raise SystemExit(f"Sonuç korunuyor: {out}")
    out.mkdir(parents=True, exist_ok=True)
    assignment = load_assignment(root)
    train_rows, validation_rows = development_rows(root)
    manifest = {
        json.loads(line)["sample_id"]: json.loads(line)
        for line in (root / "research" / "datasets" / "manifests" / "airtlab.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    }
    cache = out / "features.json"
    stored = json.loads(cache.read_text(encoding="utf-8")) if cache.exists() else {}
    for row in train_rows + validation_rows:
        if row["sample_id"] in stored:
            continue
        meta = manifest[row["sample_id"]]
        if meta["split"] == "test":
            raise RuntimeError("Test videosu okunamaz.")
        stored[row["sample_id"]] = features_of(root / "research" / "datasets" / "raw" / "airtlab" / meta["relative_path"])
        if len(stored) % 20 == 0:
            cache.write_text(json.dumps(stored), encoding="utf-8")
            print("flow", len(stored), flush=True)
    cache.write_text(json.dumps(stored), encoding="utf-8")
    selection = subset(train_rows, set(assignment["selection_groups"]))
    confirm = subset(train_rows, set(assignment["confirm_groups"]))

    def table(rows):
        return np.array([[stored[row["sample_id"]][name] for name in NAMES] for row in rows], dtype=float)

    selection_x = table(selection)
    selection_y = labels_of(selection)
    _scores, flow_ba = hgb_oof(selection_x, selection_y, groups_of(selection))
    source = root / "research" / "results" / "EXP-001-FROZEN-BASELINE" / "frame_metrics"
    names, pose_x, _y, _g = matrix(source, selection)
    pose_scores, pose_ba = group_oof(pose_x, selection_y, groups_of(selection))
    both_scores, both_ba = group_oof(np.concatenate([pose_x, selection_x], axis=1), selection_y, groups_of(selection))
    adopted = both_ba > pose_ba
    confirm_metrics = None
    if adopted:
        model_x = np.concatenate([matrix(source, selection, names)[1], selection_x], axis=1)
        confirm_metrics = fit_score(model_x, selection_y, np.concatenate([matrix(source, confirm, names)[1], table(confirm)], axis=1), labels_of(confirm))
    payload = {
        "method": "Farneback on 16 temporal samples at 160x90",
        "features": NAMES,
        "selection_flow_only_balanced_accuracy": flow_ba,
        "selection_pose_only_balanced_accuracy": pose_ba,
        "selection_pose_plus_flow_balanced_accuracy": both_ba,
        "adopted_into_hybrid": adopted,
        "confirm_once": confirm_metrics,
        "camera_motion_note": "flow_camera_coherence is the mean coefficient of variation of the flow magnitude. A low value means the motion is spatially uniform and may be camera motion.",
        "test_used": False,
        "identity_features": False,
    }
    (out / "flow_results.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print("flow", flow_ba, "pose", pose_ba, "both", both_ba, "adopted", adopted)


if __name__ == "__main__":
    main()
