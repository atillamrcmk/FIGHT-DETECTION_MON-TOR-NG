"""EXP-007 ve EXP-008. Yalnızca eğitim ve doğrulama. Test okunmaz. Dondurulmuş joblib değişmez."""

from __future__ import annotations

import json
import time
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.model_selection import GroupKFold, StratifiedKFold

from research.experiments.exp001_baseline.evaluate import dump_json
from research.experiments.exp001_baseline.metrics import classification_metrics, pr_auc, roc_auc
from research.experiments.exp002_threshold.search import load_split
from research.experiments.exp003_classical.train import video_features

PROTOCOL = """
Birincil metrik balanced accuracy. Seçim test kümesini kullanmaz.
İç ve dış katlar GroupKFold ile olay grubuna göredir.
early_stopping kapalıdır. Sklearn iç doğrulama oranı grup bütünlüğünü bozacağı için kullanılmaz.
Dondurulmuş EXP-003 dosyasına yazılmaz.
""".strip()


def matrix(frame_dir: Path, rows: list[dict], names: list[str] | None = None):
    items = [video_features(frame_dir, row["sample_id"]) for row in rows]
    names = names or list(items[0])
    values = np.array([[item[name] for name in names] for item in items], dtype=float)
    labels = np.array([1 if row["label"] == "VIOLENT" else 0 for row in rows])
    groups = np.array([row["incident_group_id"] for row in rows])
    return names, values, labels, groups


def make_model(params: dict) -> HistGradientBoostingClassifier:
    return HistGradientBoostingClassifier(
        loss="log_loss",
        learning_rate=params["learning_rate"],
        max_iter=params["max_iter"],
        max_leaf_nodes=params["max_leaf_nodes"],
        max_depth=params["max_depth"],
        min_samples_leaf=params["min_samples_leaf"],
        l2_regularization=params["l2_regularization"],
        early_stopping=False,
        class_weight="balanced",
        random_state=42,
    )


def ba_of(model, values, labels) -> float:
    predicted = model.predict(values)
    metrics = classification_metrics(
        ["VIOLENT" if item == 1 else "NON_VIOLENT" for item in labels],
        ["VIOLENT" if item == 1 else "NON_VIOLENT" for item in predicted],
    )
    return float(metrics["balanced_accuracy"] or 0.0)


def full_metrics(model, values, labels) -> dict:
    predicted = model.predict(values)
    scores = model.predict_proba(values)[:, 1]
    text_y = ["VIOLENT" if item == 1 else "NON_VIOLENT" for item in labels]
    text_p = ["VIOLENT" if item == 1 else "NON_VIOLENT" for item in predicted]
    metrics = classification_metrics(text_y, text_p)
    metrics["roc_auc"] = roc_auc(list(labels), list(scores))
    metrics["pr_auc"] = pr_auc(list(labels), list(scores))
    return metrics


def grid() -> list[dict]:
    rows = []
    for max_leaf_nodes in (15, 31):
        for min_samples_leaf in (20, 50):
            for learning_rate in (0.05, 0.08, 0.1):
                for l2_regularization in (0.0, 1.0, 10.0):
                    for max_depth in (3, None):
                        rows.append(
                            {
                                "learning_rate": learning_rate,
                                "max_iter": 80,
                                "max_leaf_nodes": max_leaf_nodes,
                                "max_depth": max_depth,
                                "min_samples_leaf": min_samples_leaf,
                                "l2_regularization": l2_regularization,
                            }
                        )
    rows.append(
        {
            "learning_rate": 0.08,
            "max_iter": 150,
            "max_leaf_nodes": 31,
            "max_depth": None,
            "min_samples_leaf": 20,
            "l2_regularization": 0.0,
            "note": "frozen_hyperparameters",
        }
    )
    return rows


def inner_score(params: dict, values, labels, groups) -> float:
    scores = []
    splitter = GroupKFold(n_splits=3)
    for train_index, held_index in splitter.split(values, labels, groups):
        model = make_model(params)
        model.fit(values[train_index], labels[train_index])
        scores.append(ba_of(model, values[held_index], labels[held_index]))
    return float(np.mean(scores))


def feature_sets(names: list[str]) -> dict[str, list[str]]:
    def keep(predicate):
        return [name for name in names if predicate(name)]

    return {
        "all": names,
        "without_constant_fight_score": [name for name in names if not name.startswith("fight_model")],
        "without_person_count": [name for name in names if name != "person_count_mean"],
        "without_frame_count": [name for name in names if name != "frames"],
        "means_only": keep(lambda name: name.endswith("_mean") or name in {"pose_quality_mean", "person_count_mean"}),
        "maxes_only": keep(lambda name: name.endswith("_max")),
        "movement_only": keep(lambda name: name.startswith("movement_score")),
    }


def main() -> None:
    root = Path(__file__).resolve().parents[3]
    source = root / "research" / "results" / "EXP-001-FROZEN-BASELINE"
    out = root / "research" / "results" / "EXP-007-REGULARIZED-HGB"
    if (out / "regularized_results.json").exists():
        raise SystemExit(f"Var olan sonuç korunuyor: {out}")
    out.mkdir(parents=True, exist_ok=True)
    frame_dir = source / "frame_metrics"
    train_rows = load_split(source / "train_predictions.csv")
    val_rows = load_split(source / "validation_predictions.csv")
    names, train_x, train_y, train_groups = matrix(frame_dir, train_rows)
    _, val_x, val_y, _val_groups = matrix(frame_dir, val_rows, names)
    started = time.perf_counter()
    candidates = grid()
    ranked = []
    for params in candidates:
        score = inner_score(params, train_x, train_y, train_groups)
        ranked.append({"params": params, "train_group_kfold_balanced_accuracy": score})
        print("grid", score, params["l2_regularization"], params["max_depth"], flush=True)
    ranked.sort(key=lambda item: item["train_group_kfold_balanced_accuracy"], reverse=True)
    selected = ranked[0]["params"]
    outer_scores = []
    outer = GroupKFold(n_splits=5)
    for fold, (train_index, held_index) in enumerate(outer.split(train_x, train_y, train_groups), start=1):
        local = []
        for params in candidates:
            local.append((inner_score(params, train_x[train_index], train_y[train_index], train_groups[train_index]), params))
        local.sort(key=lambda item: item[0], reverse=True)
        chosen = local[0][1]
        model = make_model(chosen)
        model.fit(train_x[train_index], train_y[train_index])
        held = ba_of(model, train_x[held_index], train_y[held_index])
        outer_scores.append({"fold": fold, "balanced_accuracy": held, "selected": chosen})
        print("outer", fold, held, flush=True)
    final = make_model(selected)
    final.fit(train_x, train_y)
    validation = full_metrics(final, val_x, val_y)
    train_metrics = full_metrics(final, train_x, train_y)
    joblib.dump(final, out / "hist_gradient_boosting_regularized.joblib")
    split_compare = compare_splits(train_x, train_y, train_groups)
    ablation = ablate(names, train_x, train_y, train_groups, val_x, val_y)
    payload = {
        "protocol": PROTOCOL,
        "selected_by_train_group_kfold": selected,
        "train_group_kfold_balanced_accuracy": ranked[0]["train_group_kfold_balanced_accuracy"],
        "top_five": ranked[:5],
        "nested_outer_balanced_accuracy": outer_scores,
        "nested_outer_mean": float(np.mean([item["balanced_accuracy"] for item in outer_scores])),
        "train_in_sample": train_metrics,
        "validation_once": validation,
        "split_protocol_on_train": split_compare,
        "feature_ablation": ablation,
        "seconds": time.perf_counter() - started,
        "test_used": False,
    }
    dump_json(out / "regularized_results.json", payload)
    print("selected_val_ba", validation["balanced_accuracy"], "nested", payload["nested_outer_mean"])


def compare_splits(values, labels, groups) -> dict:
    frozen = {
        "learning_rate": 0.08,
        "max_iter": 150,
        "max_leaf_nodes": 31,
        "max_depth": None,
        "min_samples_leaf": 20,
        "l2_regularization": 0.0,
    }
    group_scores = []
    for train_index, held_index in GroupKFold(n_splits=5).split(values, labels, groups):
        model = make_model(frozen)
        model.fit(values[train_index], labels[train_index])
        group_scores.append(ba_of(model, values[held_index], labels[held_index]))
    video_scores = []
    leaked_pairs = 0
    for train_index, held_index in StratifiedKFold(n_splits=5, shuffle=True, random_state=42).split(values, labels):
        model = make_model(frozen)
        model.fit(values[train_index], labels[train_index])
        video_scores.append(ba_of(model, values[held_index], labels[held_index]))
        leaked_pairs += len(set(groups[train_index]) & set(groups[held_index]))
    return {
        "model": "frozen_hyperparameters",
        "group_kfold_mean_balanced_accuracy": float(np.mean(group_scores)),
        "group_kfold_folds": group_scores,
        "video_stratified_kfold_mean_balanced_accuracy": float(np.mean(video_scores)),
        "video_stratified_kfold_folds": video_scores,
        "folds_with_same_group_on_both_sides": leaked_pairs,
        "note": "Video katlaması aynı olayın kameralarını ayırabilir. Bu bir literatür iddiası değil, eğitim kümesi üzerindeki ölçümdür.",
    }


def ablate(names, train_x, train_y, train_groups, val_x, val_y) -> list[dict]:
    frozen = {
        "learning_rate": 0.08,
        "max_iter": 150,
        "max_leaf_nodes": 31,
        "max_depth": None,
        "min_samples_leaf": 20,
        "l2_regularization": 0.0,
    }
    rows = []
    name_index = {name: index for index, name in enumerate(names)}
    for set_name, columns in feature_sets(names).items():
        indexes = [name_index[name] for name in columns]
        scores = []
        for train_index, held_index in GroupKFold(n_splits=5).split(train_x, train_y, train_groups):
            model = make_model(frozen)
            model.fit(train_x[train_index][:, indexes], train_y[train_index])
            scores.append(ba_of(model, train_x[held_index][:, indexes], train_y[held_index]))
        model = make_model(frozen)
        model.fit(train_x[:, indexes], train_y)
        validation = full_metrics(model, val_x[:, indexes], val_y)
        rows.append(
            {
                "set": set_name,
                "features": columns,
                "train_group_kfold_mean_balanced_accuracy": float(np.mean(scores)),
                "validation_balanced_accuracy": validation["balanced_accuracy"],
                "validation_f1": validation["f1"],
            }
        )
    return rows


if __name__ == "__main__":
    main()
