"""EXP-012. Eğitimdeki grup dışı skorlarla birleştirme. Test yok."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold

from research.experiments.exp001_baseline.metrics import classification_metrics
from research.experiments.exp002_threshold.search import load_split
from research.experiments.exp007_regularized.train import make_model, matrix
from research.experiments.exp010_temporal.train import load_embeddings


FROZEN = {
    "learning_rate": 0.08,
    "max_iter": 150,
    "max_leaf_nodes": 31,
    "max_depth": None,
    "min_samples_leaf": 20,
    "l2_regularization": 0.0,
}


def ba(labels, scores) -> float:
    predicted = ["VIOLENT" if item >= 0.5 else "NON_VIOLENT" for item in scores]
    text = ["VIOLENT" if item == 1 else "NON_VIOLENT" for item in labels]
    return float(classification_metrics(text, predicted)["balanced_accuracy"] or 0.0)


def full(labels, scores) -> dict:
    predicted = ["VIOLENT" if item >= 0.5 else "NON_VIOLENT" for item in scores]
    text = ["VIOLENT" if item == 1 else "NON_VIOLENT" for item in labels]
    metrics = classification_metrics(text, predicted)
    return metrics


def oof_pose(values, labels, groups) -> np.ndarray:
    scores = np.zeros(len(labels), dtype=float)
    for train_index, held_index in GroupKFold(n_splits=5).split(values, labels, groups):
        model = make_model(FROZEN)
        model.fit(values[train_index], labels[train_index])
        scores[held_index] = model.predict_proba(values[held_index])[:, 1]
    return scores


def oof_rgb(values, labels, groups) -> np.ndarray:
    pooled = values.mean(axis=1)
    scores = np.zeros(len(labels), dtype=float)
    for train_index, held_index in GroupKFold(n_splits=5).split(pooled, labels, groups):
        model = LogisticRegression(max_iter=400, class_weight="balanced", random_state=42)
        model.fit(pooled[train_index], labels[train_index])
        scores[held_index] = model.predict_proba(pooled[held_index])[:, 1]
    return scores


def main() -> None:
    root = Path(__file__).resolve().parents[3]
    source = root / "research" / "results" / "EXP-001-FROZEN-BASELINE"
    out = root / "research" / "results" / "EXP-012-FUSION"
    if (out / "fusion_results.json").exists():
        raise SystemExit("Birleştirme sonucu zaten var.")
    out.mkdir(parents=True, exist_ok=True)
    frame_dir = source / "frame_metrics"
    train_rows = load_split(source / "train_predictions.csv")
    val_rows = load_split(source / "validation_predictions.csv")
    names, train_x, train_y, train_groups = matrix(frame_dir, train_rows)
    _, val_x, val_y, _groups = matrix(frame_dir, val_rows, names)
    cache = root / "research" / "datasets" / "embedding_cache" / "efficientnet_b0_16"
    train_embed = load_embeddings(cache, train_rows, 8)
    val_embed = load_embeddings(cache, val_rows, 8)
    pose_oof = oof_pose(train_x, train_y, train_groups)
    rgb_oof = oof_rgb(train_embed, train_y, train_groups)
    pose_model = make_model(FROZEN)
    pose_model.fit(train_x, train_y)
    rgb_model = LogisticRegression(max_iter=400, class_weight="balanced", random_state=42)
    rgb_model.fit(train_embed.mean(axis=1), train_y)
    pose_val = pose_model.predict_proba(val_x)[:, 1]
    rgb_val = rgb_model.predict_proba(val_embed.mean(axis=1))[:, 1]
    quality = train_x[:, names.index("pose_quality_mean")]
    quality_val = val_x[:, names.index("pose_quality_mean")]
    methods = []
    for weight in [index / 10 for index in range(11)]:
        train_scores = weight * rgb_oof + (1.0 - weight) * pose_oof
        val_scores = weight * rgb_val + (1.0 - weight) * pose_val
        methods.append(
            {
                "method": "weighted_average" if weight not in {0.0, 0.5, 1.0} else {0.0: "pose_only", 0.5: "equal_average", 1.0: "rgb_only"}[weight],
                "rgb_weight": weight,
                "train_oof_balanced_accuracy": ba(train_y, train_scores),
                "validation": full(val_y, val_scores),
            }
        )
    stack = LogisticRegression(max_iter=400, class_weight="balanced", random_state=42)
    stack.fit(np.column_stack([pose_oof, rgb_oof]), train_y)
    stack_val = stack.predict_proba(np.column_stack([pose_val, rgb_val]))[:, 1]
    methods.append(
        {
            "method": "out_of_fold_stacking",
            "train_oof_balanced_accuracy": ba(train_y, stack.predict_proba(np.column_stack([pose_oof, rgb_oof]))[:, 1]),
            "validation": full(val_y, stack_val),
            "coefficients": stack.coef_[0].tolist(),
        }
    )
    pose_cal = IsotonicRegression(out_of_bounds="clip")
    rgb_cal = IsotonicRegression(out_of_bounds="clip")
    pose_cal.fit(pose_oof, train_y)
    rgb_cal.fit(rgb_oof, train_y)
    cal_train = 0.5 * (pose_cal.predict(pose_oof) + rgb_cal.predict(rgb_oof))
    cal_val = 0.5 * (pose_cal.predict(pose_val) + rgb_cal.predict(rgb_val))
    methods.append(
        {
            "method": "calibrated_equal_average",
            "train_oof_balanced_accuracy": ba(train_y, cal_train),
            "validation": full(val_y, cal_val),
        }
    )
    best_quality = None
    for quantile in (0.25, 0.5, 0.75):
        threshold = float(np.quantile(quality, quantile))
        train_scores = np.where(quality < threshold, pose_oof, 0.5 * (pose_oof + rgb_oof))
        val_scores = np.where(quality_val < threshold, pose_val, 0.5 * (pose_val + rgb_val))
        row = {
            "method": "quality_aware",
            "pose_quality_quantile": quantile,
            "threshold": threshold,
            "train_oof_balanced_accuracy": ba(train_y, train_scores),
            "validation": full(val_y, val_scores),
        }
        methods.append(row)
        if best_quality is None or row["train_oof_balanced_accuracy"] > best_quality["train_oof_balanced_accuracy"]:
            best_quality = row
    singles = [item for item in methods if item["method"] in {"pose_only", "rgb_only"}]
    fusions = [item for item in methods if item["method"] not in {"pose_only", "rgb_only"}]
    best_single = max(singles, key=lambda item: item["train_oof_balanced_accuracy"])
    best_fusion = max(fusions, key=lambda item: item["train_oof_balanced_accuracy"])
    selected = best_fusion if best_fusion["train_oof_balanced_accuracy"] > best_single["train_oof_balanced_accuracy"] else best_single
    payload = {
        "protocol": "Poz ortağı dondurulmuş HGB. RGB ortağı, 10000 parametrenin altındaki başlıklar içinde eğitim GroupKFold birincisi olan 8 karelik ortalama havuzdur. 7.2 milyon parametreli transformer doğrulamada 0.729'a düştüğü için birleştirmeye alınmadı. Seçim eğitim OOF dengeli doğruluğudur.",
        "methods": methods,
        "selected_by_train_oof": selected,
        "best_single_by_train_oof": best_single,
        "best_fusion_by_train_oof": best_fusion,
        "fusion_adopted": selected is best_fusion,
        "test_used": False,
    }
    (out / "fusion_results.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(selected["method"], selected["train_oof_balanced_accuracy"], selected["validation"]["balanced_accuracy"])


if __name__ == "__main__":
    main()
