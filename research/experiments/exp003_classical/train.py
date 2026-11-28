"""EXP-003. Video özeti özellikler. Ölçek eğitim kümesinden öğrenilir. Test kümesi yok."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from research.experiments.exp001_baseline.evaluate import dump_json
from research.experiments.exp001_baseline.metrics import classification_metrics
from research.experiments.exp002_threshold.search import load_split

KEYS = [
    "movement_score",
    "pose_agitation_score",
    "interaction_score",
    "clustering_score",
    "scene_motion_score",
    "fight_model_score",
]


def video_features(frame_dir: Path, sample_id: str) -> dict[str, float]:
    rows = []
    with (frame_dir / f"{sample_id}.csv").open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            if row.get("available_feature_components"):
                rows.append(row)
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


def auc_feature(labels: list[str], values: list[float]) -> float | None:
    from research.experiments.exp001_baseline.metrics import roc_auc

    y = [1 if label == "VIOLENT" else 0 for label in labels]
    return roc_auc(y, values)


def fit_and_score(name: str, model, train_x, train_y, train_groups, val_x, val_y) -> dict:
    pipeline = model
    folds = []
    splitter = GroupKFold(n_splits=5)
    for fold, (train_index, held_index) in enumerate(splitter.split(train_x, train_y, train_groups), start=1):
        pipeline.fit(train_x[train_index], train_y[train_index])
        held_pred = pipeline.predict(train_x[held_index])
        metrics = classification_metrics(
            ["VIOLENT" if item == 1 else "NON_VIOLENT" for item in train_y[held_index]],
            ["VIOLENT" if item == 1 else "NON_VIOLENT" for item in held_pred],
        )
        folds.append({"fold": fold, "balanced_accuracy": metrics["balanced_accuracy"], "f1": metrics["f1"]})
    pipeline.fit(train_x, train_y)
    val_pred = pipeline.predict(val_x)
    val_score = pipeline.predict_proba(val_x)[:, 1]
    labels = ["VIOLENT" if item == 1 else "NON_VIOLENT" for item in val_y]
    predictions = ["VIOLENT" if item == 1 else "NON_VIOLENT" for item in val_pred]
    metrics = classification_metrics(labels, predictions)
    from research.experiments.exp001_baseline.metrics import pr_auc, roc_auc

    metrics["roc_auc"] = roc_auc(list(val_y), list(val_score))
    metrics["pr_auc"] = pr_auc(list(val_y), list(val_score))
    metrics["group_kfold_train"] = folds
    return {"name": name, "metrics": metrics, "model": pipeline}


def main() -> None:
    root = Path(__file__).resolve().parents[3]
    source = root / "research" / "results" / "EXP-001-FROZEN-BASELINE"
    out = root / "research" / "results" / "EXP-003-CLASSICAL"
    if out.exists():
        raise SystemExit(f"Var olan sonuç korunuyor: {out}")
    out.mkdir(parents=True)
    train_rows = load_split(source / "train_predictions.csv")
    val_rows = load_split(source / "validation_predictions.csv")
    frame_dir = source / "frame_metrics"
    names = None
    def matrix(rows):
        nonlocal names
        items = [video_features(frame_dir, row["sample_id"]) for row in rows]
        names = list(items[0])
        return np.array([[item[name] for name in names] for item in items], dtype=float)

    train_x = matrix(train_rows)
    val_x = matrix(val_rows)
    train_y = np.array([1 if row["label"] == "VIOLENT" else 0 for row in train_rows])
    val_y = np.array([1 if row["label"] == "VIOLENT" else 0 for row in val_rows])
    groups = np.array([row["incident_group_id"] for row in train_rows])
    feature_rows = []
    for index, name in enumerate(names):
        feature_rows.append(
            {
                "feature": name,
                "train_roc_auc": auc_feature([row["label"] for row in train_rows], list(train_x[:, index])),
                "validation_roc_auc": auc_feature([row["label"] for row in val_rows], list(val_x[:, index])),
                "missing_rate": float(np.isnan(train_x[:, index]).mean()),
            }
        )
    dump_json(out / "feature_separation.json", feature_rows)
    models = {
        "logistic_regression": Pipeline(
            [
                ("scaler", StandardScaler()),
                ("model", LogisticRegression(max_iter=500, class_weight="balanced", random_state=42)),
            ]
        ),
        "random_forest": RandomForestClassifier(
            n_estimators=200, max_depth=8, class_weight="balanced", random_state=42, n_jobs=1
        ),
        "hist_gradient_boosting": HistGradientBoostingClassifier(
            max_iter=150, learning_rate=0.08, class_weight="balanced", random_state=42
        ),
    }
    results = []
    best_name = None
    best_ba = -1
    for name, model in models.items():
        fitted = fit_and_score(name, model, train_x, train_y, groups, val_x, val_y)
        payload = {"name": name, "validation": fitted["metrics"]}
        if hasattr(fitted["model"], "named_steps") and "model" in fitted["model"].named_steps:
            coefficients = fitted["model"].named_steps["model"].coef_[0]
            payload["coefficients"] = {feature: float(value) for feature, value in zip(names, coefficients)}
        if hasattr(fitted["model"], "feature_importances_"):
            payload["importances"] = {feature: float(value) for feature, value in zip(names, fitted["model"].feature_importances_)}
        results.append(payload)
        joblib.dump(fitted["model"], out / f"{name}.joblib")
        score = fitted["metrics"]["balanced_accuracy"] or -1
        if score > best_ba:
            best_ba = score
            best_name = name
    summary = {
        "selection_rule": "Adaylar küçük ve sabittir. Kaydedilen en iyi aday, doğrulama balanced accuracy değerine göre sıralanır. Bu sıralama test kümesini kullanmaz. Canlı risk motoru değişmez.",
        "best_validation_balanced_accuracy": best_name,
        "models": results,
        "features": names,
        "xgboost": "Kurulmadı. HistGradientBoosting aynı ailede tutuldu.",
        "lightgbm": "Kurulmadı.",
    }
    dump_json(out / "classical_results.json", summary)
    phase = root / "research" / "phase_06"
    phase.mkdir(parents=True, exist_ok=True)
    lines = ["# Klasik modeller", "", f"Doğrulama balanced accuracy sırasının başı: `{best_name}`.", ""]
    for item in results:
        metrics = item["validation"]
        lines.append(
            f"- {item['name']}: F1 {metrics['f1']:.3f}, balanced accuracy {metrics['balanced_accuracy']:.3f}, precision {metrics['precision']:.3f}, recall {metrics['recall']:.3f}, MCC {metrics['mcc']:.3f}, ROC-AUC {metrics['roc_auc']:.3f}"
        )
    (phase / "CLASSICAL_RESULTS.md").write_text("\n".join(lines), encoding="utf-8")
    print(best_name, best_ba)


if __name__ == "__main__":
    main()
