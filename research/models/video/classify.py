"""Kat dışı lojistik regresyon. Ölçek ve C yalnızca eğitim katında öğrenilir."""

from __future__ import annotations

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold
from sklearn.preprocessing import StandardScaler

from research.experiments.exp001_baseline.metrics import classification_metrics, pr_auc, roc_auc


def _fit_predict(train_x, train_y, test_x, seed: int, c_value: float) -> np.ndarray:
    scaler = StandardScaler()
    train_s = scaler.fit_transform(train_x)
    test_s = scaler.transform(test_x)
    model = LogisticRegression(C=c_value, max_iter=400, solver="lbfgs", random_state=seed)
    model.fit(train_s, train_y)
    return model.predict_proba(test_s)[:, 1]


def _choose_c(train_x, train_y, groups, seed: int) -> float:
    unique_groups = np.unique(groups)
    if len(unique_groups) < 3:
        return 1.0
    splits = min(3, len(unique_groups))
    folder = GroupKFold(n_splits=splits)
    grid = (0.1, 1.0, 10.0)
    best_c = 1.0
    best_score = -1.0
    for c_value in grid:
        scores = []
        for inner_train, inner_test in folder.split(train_x, train_y, groups):
            probability = _fit_predict(train_x[inner_train], train_y[inner_train], train_x[inner_test], seed, c_value)
            prediction = np.where(probability >= 0.5, "VIOLENT", "NON_VIOLENT")
            labels = np.where(train_y[inner_test] == 1, "VIOLENT", "NON_VIOLENT")
            metrics = classification_metrics(labels.tolist(), prediction.tolist())
            value = metrics["balanced_accuracy"]
            if value is not None:
                scores.append(value)
        mean = float(np.mean(scores)) if scores else -1.0
        if mean > best_score:
            best_score = mean
            best_c = c_value
    return best_c


def cross_validate(features: np.ndarray, labels: np.ndarray, groups: np.ndarray, *, folds: int, seed: int) -> dict:
    folder = GroupKFold(n_splits=folds)
    probability = np.zeros(len(labels), dtype=np.float64)
    chosen = []
    for train_index, test_index in folder.split(features, labels, groups):
        c_value = _choose_c(features[train_index], labels[train_index], groups[train_index], seed)
        chosen.append(c_value)
        probability[test_index] = _fit_predict(
            features[train_index], labels[train_index], features[test_index], seed, c_value
        )
    text_labels = ["VIOLENT" if item == 1 else "NON_VIOLENT" for item in labels]
    text_predictions = ["VIOLENT" if item >= 0.5 else "NON_VIOLENT" for item in probability]
    metrics = classification_metrics(text_labels, text_predictions)
    binary = [int(item) for item in labels]
    metrics["roc_auc"] = roc_auc(binary, probability.tolist())
    metrics["pr_auc"] = pr_auc(binary, probability.tolist())
    metrics["accuracy"] = metrics.get("accuracy")
    return {
        "metrics": metrics,
        "probability": probability,
        "prediction": text_predictions,
        "chosen_c": chosen,
        "threshold": 0.5,
        "folds": folds,
        "seed": seed,
    }
